"""Interface de linha de comando do Olho na Câmara.

Comandos:
    python -m olho_na_camara coletar   --cidade para-de-minas
    python -m olho_na_camara gerar     --cidade para-de-minas
    python -m olho_na_camara atualizar --cidade para-de-minas   (coleta + gera)
    python -m olho_na_camara servir    --cidade para-de-minas   (pré-visualizar)
    python -m olho_na_camara resumo    --cidade para-de-minas
    python -m olho_na_camara manual-html
"""

from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import sys
from pathlib import Path

from . import banco, coletor, gerador
from .manual import markdown_para_html


def _raiz() -> Path:
    """Raiz do projeto: pasta atual se tiver config/, senão a pasta do pacote."""
    atual = Path.cwd()
    if (atual / "config" / "cidades").is_dir():
        return atual
    return Path(__file__).resolve().parent.parent


def carregar_config(raiz: Path, slug: str) -> dict:
    caminho = raiz / "config" / "cidades" / f"{slug}.json"
    if not caminho.exists():
        disponiveis = sorted(
            p.stem for p in (raiz / "config" / "cidades").glob("*.json")
        )
        raise SystemExit(
            f"Cidade '{slug}' não encontrada em {caminho}. "
            f"Disponíveis: {', '.join(disponiveis) or 'nenhuma'}. "
            "Veja no MANUAL.md como adicionar uma cidade."
        )
    return json.loads(caminho.read_text(encoding="utf-8"))


def _restaurar_banco_demonstracao(raiz: Path) -> None:
    """Recria o banco de demonstração a partir da cópia em texto (.b64).

    No repositório público o banco vai codificado em base64
    (dados/olho-na-camara.sqlite3.b64), porque arquivo binário não passa
    em todo caminho de envio. Se o .sqlite3 ainda não existe e a cópia
    .b64 está presente, ela é decodificada uma única vez; depois disso o
    banco local é um arquivo comum, que a coleta atualiza normalmente.
    """
    destino = raiz / "dados" / "olho-na-camara.sqlite3"
    origem = raiz / "dados" / "olho-na-camara.sqlite3.b64"
    if destino.exists() or not origem.exists():
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(base64.b64decode(origem.read_text(encoding="ascii")))


def _conexao(raiz: Path):
    _restaurar_banco_demonstracao(raiz)
    return banco.conectar(raiz / "dados" / "olho-na-camara.sqlite3")


def comando_coletar(args: argparse.Namespace) -> int:
    raiz = _raiz()
    config = carregar_config(raiz, args.cidade)
    anos = [int(a) for a in args.anos.split(",")] if args.anos else None
    print(f"Coletando {config['nome']}/{config['uf']} de {config['url_sapl']} …")
    try:
        relatorio = coletor.coletar_cidade(
            config,
            _conexao(raiz),
            raiz / "cache",
            anos=anos,
            usar_cache=not args.sem_cache,
            limite_paginas=args.limite_paginas,
        )
    except coletor.PararColeta as erro:
        print(f"\n{erro}", file=sys.stderr)
        return 2
    caminho_relatorio = raiz / "dados" / f"relatorio-coleta-{args.cidade}.json"
    caminho_relatorio.parent.mkdir(parents=True, exist_ok=True)
    caminho_relatorio.write_text(
        json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"Coleta concluída: {relatorio.get('vereadores', 0)} vereadores, "
        f"{relatorio.get('materias', 0)} matérias, "
        f"{relatorio.get('sessoes', 0)} sessões, "
        f"{relatorio.get('presencas', 0)} presenças."
    )
    for limitacao in relatorio.get("limitacoes", []):
        print(f"  limitação: {limitacao}")
    print(f"Relatório: {caminho_relatorio}")
    return 0


def comando_gerar(args: argparse.Namespace) -> int:
    raiz = _raiz()
    config = carregar_config(raiz, args.cidade)
    resultado = gerador.gerar_site(config, _conexao(raiz), raiz / "site")
    print(
        f"Site gerado em {resultado['pasta']} "
        f"({resultado['vereadores']} vereadores, {resultado['materias']} matérias)."
    )
    print(f"Abra: {Path(resultado['pasta']) / 'index.html'}")
    return 0


def comando_atualizar(args: argparse.Namespace) -> int:
    codigo = comando_coletar(args)
    if codigo:
        return codigo
    return comando_gerar(args)


def comando_servir(args: argparse.Namespace) -> int:
    raiz = _raiz()
    pasta = raiz / "site" / args.cidade
    if not (pasta / "index.html").exists():
        print("Site ainda não gerado. Rode antes: atualizar --cidade " + args.cidade)
        return 1
    manipulador = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(pasta)
    )
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", args.porta), manipulador)
    print(f"Pré-visualização em http://127.0.0.1:{args.porta}/  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    return 0


def comando_resumo(args: argparse.Namespace) -> int:
    raiz = _raiz()
    config = carregar_config(raiz, args.cidade)
    conexao = _conexao(raiz)
    slug = config["slug"]
    for tabela in ("vereadores", "materias", "sessoes", "presencas", "autorias"):
        total = conexao.execute(
            f"SELECT COUNT(*) FROM {tabela} WHERE cidade_slug = ?", (slug,)
        ).fetchone()[0]
        print(f"{tabela}: {total}")
    for linha in conexao.execute(
        "SELECT categoria, COUNT(*) AS total FROM materias "
        "WHERE cidade_slug = ? GROUP BY categoria ORDER BY total DESC",
        (slug,),
    ):
        print(f"  {linha['categoria']}: {linha['total']}")
    coleta = conexao.execute(
        "SELECT terminada_em, status FROM coletas WHERE cidade_slug = ? "
        "ORDER BY id DESC LIMIT 1",
        (slug,),
    ).fetchone()
    if coleta:
        print(f"última coleta: {coleta['terminada_em']} ({coleta['status']})")
    return 0


def comando_manual_html(args: argparse.Namespace) -> int:
    raiz = _raiz()
    origem = raiz / "MANUAL.md"
    destino = raiz / "MANUAL.html"
    destino.write_text(
        markdown_para_html(origem.read_text(encoding="utf-8"), "Manual — Olho na Câmara"),
        encoding="utf-8",
    )
    print(f"Manual HTML gerado: {destino}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="olho_na_camara",
        description="Transparência da Câmara com dados públicos do SAPL.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    def comum(p: argparse.ArgumentParser) -> None:
        p.add_argument("--cidade", default="para-de-minas", help="slug da cidade")

    p_coletar = sub.add_parser("coletar", help="lê a API pública do SAPL para o banco")
    comum(p_coletar)
    p_coletar.add_argument("--anos", help="anos separados por vírgula, ex.: 2025,2026")
    p_coletar.add_argument("--sem-cache", action="store_true", help="ignora o cache em disco")
    p_coletar.add_argument(
        "--limite-paginas",
        type=int,
        default=None,
        help="limita páginas por endpoint (teste rápido)",
    )
    p_coletar.set_defaults(funcao=comando_coletar)

    p_gerar = sub.add_parser("gerar", help="gera o site estático a partir do banco")
    comum(p_gerar)
    p_gerar.set_defaults(funcao=comando_gerar)

    p_atualizar = sub.add_parser("atualizar", help="coleta e gera o site")
    comum(p_atualizar)
    p_atualizar.add_argument("--anos")
    p_atualizar.add_argument("--sem-cache", action="store_true")
    p_atualizar.add_argument("--limite-paginas", type=int, default=None)
    p_atualizar.set_defaults(funcao=comando_atualizar)

    p_servir = sub.add_parser("servir", help="pré-visualiza o site localmente")
    comum(p_servir)
    p_servir.add_argument("--porta", type=int, default=8765)
    p_servir.set_defaults(funcao=comando_servir)

    p_resumo = sub.add_parser("resumo", help="mostra contagens do banco")
    comum(p_resumo)
    p_resumo.set_defaults(funcao=comando_resumo)

    p_manual = sub.add_parser("manual-html", help="gera MANUAL.html a partir do MANUAL.md")
    p_manual.set_defaults(funcao=comando_manual_html)

    args = parser.parse_args(argv)
    return args.funcao(args)


if __name__ == "__main__":
    raise SystemExit(main())
