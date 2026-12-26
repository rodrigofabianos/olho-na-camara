"""Coletor da API pública do SAPL (Sistema de Apoio ao Processo Legislativo).

Princípios:
- Só dados públicos, sem login, sem chave de API.
- User-Agent identificando o projeto, pausa entre requisições e cache em
  disco, para não sobrecarregar o servidor da Câmara.
- 429/403 = parar na hora, sem insistir. Erros 5xx/rede: no máximo 2 novas
  tentativas com espera crescente.
- Paginação seguindo o formato do SAPL: {"pagination": {...}, "results": [...]}.
- Se um recurso não existir numa instância, a coleta registra a limitação e
  segue com o restante, em vez de inventar dado.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import banco
from .classificacao import classificar

FUSO_PADRAO = timezone(timedelta(hours=-3))  # America/Sao_Paulo, sem horário de verão


class PararColeta(Exception):
    """O servidor pediu para parar (429/403). Não insistir."""


class RecursoIndisponivel(Exception):
    """Endpoint ausente nesta instância do SAPL (404). Degradar com elegância."""


def agora_iso() -> str:
    return datetime.now(FUSO_PADRAO).isoformat(timespec="seconds")


class ClienteSapl:
    def __init__(
        self,
        config: dict,
        pasta_cache: Path,
        usar_cache: bool = True,
        limite_paginas: int | None = None,
    ) -> None:
        self.base = config["url_sapl"].rstrip("/")
        coleta = config.get("coleta", {})
        self.pausa = float(coleta.get("pausa_entre_requisicoes_segundos", 0.35))
        self.tamanho_pagina = int(coleta.get("tamanho_pagina", 100))
        self.cache_horas = float(coleta.get("cache_horas", 12))
        self.user_agent = coleta.get(
            "user_agent", "OlhoNaCamara/1.0 (transparencia cidada; dados publicos)"
        )
        self.pasta_cache = pasta_cache
        self.usar_cache = usar_cache
        self.limite_paginas = limite_paginas
        self.requisicoes_rede = 0
        self.requisicoes_cache = 0
        pasta_cache.mkdir(parents=True, exist_ok=True)

    # -- HTTP com cache -------------------------------------------------
    def _caminho_cache(self, url: str) -> Path:
        chave = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.pasta_cache / f"{chave}.json"

    def _ler_cache(self, url: str) -> dict | None:
        if not self.usar_cache:
            return None
        caminho = self._caminho_cache(url)
        if not caminho.exists():
            return None
        idade = time.time() - caminho.stat().st_mtime
        if idade > self.cache_horas * 3600:
            return None
        try:
            return json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def _buscar(self, url: str) -> dict:
        em_cache = self._ler_cache(url)
        if em_cache is not None:
            self.requisicoes_cache += 1
            return em_cache

        ultima_falha: Exception | None = None
        for tentativa in range(3):
            if tentativa:
                time.sleep(2**tentativa)  # espera crescente: 2s, 4s
            requisicao = urllib.request.Request(
                url,
                headers={
                    "User-Agent": self.user_agent,
                    "Accept": "application/json",
                },
            )
            try:
                with urllib.request.urlopen(requisicao, timeout=60) as resposta:
                    dados = json.loads(resposta.read().decode("utf-8"))
                self.requisicoes_rede += 1
                self._caminho_cache(url).write_text(
                    json.dumps(dados, ensure_ascii=False), encoding="utf-8"
                )
                time.sleep(self.pausa)
                return dados
            except urllib.error.HTTPError as erro:
                if erro.code in (403, 429):
                    raise PararColeta(
                        f"O SAPL respondeu HTTP {erro.code} em {url}. "
                        "Coleta interrompida sem insistir; tente mais tarde."
                    ) from erro
                if erro.code == 404:
                    raise RecursoIndisponivel(url) from erro
                ultima_falha = erro
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as erro:
                ultima_falha = erro
        raise RuntimeError(f"Falha ao buscar {url}: {ultima_falha}")

    # -- Paginação --------------------------------------------------------
    def listar(self, caminho: str, parametros: dict | None = None) -> list[dict]:
        """Lê todas as páginas de um endpoint de lista do SAPL."""
        parametros = dict(parametros or {})
        parametros.setdefault("page_size", self.tamanho_pagina)
        resultados: list[dict] = []
        pagina = 1
        while True:
            consulta = urllib.parse.urlencode({**parametros, "page": pagina})
            url = f"{self.base}{caminho}?{consulta}"
            dados = self._buscar(url)
            resultados.extend(dados.get("results", []))
            paginacao = dados.get("pagination", {})
            proxima = paginacao.get("next_page")
            if not proxima:
                return resultados
            if self.limite_paginas and pagina >= self.limite_paginas:
                return resultados
            pagina = int(proxima)


def _https(url: str | None) -> str | None:
    if url and url.startswith("http://"):
        return "https://" + url[len("http://"):]
    return url


def coletar_cidade(
    config: dict,
    conexao: sqlite3.Connection,
    pasta_cache: Path,
    anos: list[int] | None = None,
    usar_cache: bool = True,
    limite_paginas: int | None = None,
    registrar=print,
) -> dict:
    """Coleta vereadores, matérias, sessões e presenças de uma cidade.

    Retorna um relatório (dict) com contagens, endpoints e limitações.
    """
    slug = config["slug"]
    endpoints = config["endpoints"]
    cliente = ClienteSapl(config, pasta_cache, usar_cache, limite_paginas)
    relatorio: dict = {
        "cidade": slug,
        "iniciada_em": agora_iso(),
        "endpoints": {},
        "limitacoes": [],
    }
    cursor = conexao.execute(
        "INSERT INTO coletas (cidade_slug, iniciada_em, status) VALUES (?, ?, 'rodando')",
        (slug, relatorio["iniciada_em"]),
    )
    coleta_id = cursor.lastrowid
    conexao.commit()

    def listar_registrando(nome: str, parametros: dict | None = None) -> list[dict]:
        caminho = endpoints[nome]
        try:
            itens = cliente.listar(caminho, parametros)
        except RecursoIndisponivel:
            relatorio["limitacoes"].append(
                f"Endpoint {caminho} não existe nesta instância do SAPL; "
                f"recurso '{nome}' ignorado."
            )
            relatorio["endpoints"][nome] = {"caminho": caminho, "total": 0}
            return []
        relatorio["endpoints"][nome] = {"caminho": caminho, "total": len(itens)}
        registrar(f"  {nome}: {len(itens)} registros")
        return itens

    try:
        banco.salvar_cidade(conexao, config)

        # Legislatura configurada (ou a atual, se o número não for dado).
        legislaturas = listar_registrando("legislatura")
        numero = config.get("legislatura_numero")
        legislatura = next(
            (l for l in legislaturas if l.get("numero") == numero),
            legislaturas[0] if legislaturas else None,
        )
        if legislatura is None:
            raise RuntimeError("Nenhuma legislatura encontrada no SAPL.")
        legislatura_id = legislatura["id"]
        relatorio["legislatura"] = {
            "id": legislatura_id,
            "rotulo": legislatura.get("__str__", "").strip(),
        }

        # Partidos e filiações: vale a filiação mais recente sem desfiliação.
        partidos = listar_registrando("partido")
        for partido in partidos:
            conexao.execute(
                "INSERT OR REPLACE INTO partidos VALUES (?, ?, ?, ?)",
                (slug, partido["id"], partido.get("sigla"), partido.get("nome")),
            )
        filiacoes = listar_registrando("filiacao")
        partido_do_vereador: dict[int, int] = {}
        for filiacao in sorted(filiacoes, key=lambda f: f.get("data") or ""):
            if not filiacao.get("data_desfiliacao"):
                partido_do_vereador[filiacao["parlamentar"]] = filiacao["partido"]

        # Mandatos da legislatura definem quem são os vereadores atuais.
        mandatos = listar_registrando("mandato", {"legislatura": legislatura_id})
        mandato_por_parlamentar = {m["parlamentar"]: m for m in mandatos}

        parlamentares = listar_registrando("parlamentar")
        vereadores = [
            p for p in parlamentares if p["id"] in mandato_por_parlamentar
        ]
        if not vereadores:
            relatorio["limitacoes"].append(
                "Nenhum mandato encontrado para a legislatura; "
                "usando parlamentares marcados como ativos."
            )
            vereadores = [p for p in parlamentares if p.get("ativo")]
        for vereador in vereadores:
            mandato = mandato_por_parlamentar.get(vereador["id"], {})
            conexao.execute(
                """
                INSERT OR REPLACE INTO vereadores VALUES
                (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slug,
                    vereador["id"],
                    vereador.get("nome_completo"),
                    vereador.get("nome_parlamentar"),
                    partido_do_vereador.get(vereador["id"]),
                    _https(vereador.get("fotografia")),
                    vereador.get("email") or None,
                    mandato.get("votos_recebidos"),
                    1 if mandato.get("titular") else 0,
                    1 if vereador.get("ativo") else 0,
                ),
            )
        relatorio["vereadores"] = len(vereadores)
        ids_vereadores = {v["id"] for v in vereadores}

        # Autores: no SAPL, autor do tipo 1 é parlamentar e object_id é o
        # id do parlamentar. Os demais (prefeitura, comissões, órgãos) entram
        # só com o nome, sem virar vereador.
        autores = listar_registrando("autor")
        autor_por_id = {a["id"]: a for a in autores}

        tipos = listar_registrando("tipo_materia")
        tipo_por_id = {t["id"]: t for t in tipos}
        for tipo in tipos:
            conexao.execute(
                "INSERT OR REPLACE INTO tipos_materia VALUES (?, ?, ?, ?)",
                (slug, tipo["id"], tipo.get("sigla"), tipo.get("descricao")),
            )

        # Matérias por ano, a partir da data inicial configurada.
        ano_inicial = int(str(config.get("data_inicio", "2025-01-01"))[:4])
        ano_atual = datetime.now(FUSO_PADRAO).year
        anos_coleta = anos or list(range(ano_inicial, ano_atual + 1))
        relatorio["anos"] = anos_coleta
        total_materias = 0
        por_categoria: dict[str, int] = {}
        por_tipo: dict[str, int] = {}
        por_ano: dict[str, int] = {}
        for ano in anos_coleta:
            materias = listar_registrando("materia", {"ano": ano})
            # listar_registrando sobrescreve a entrada; guardamos o detalhe.
            relatorio["endpoints"].setdefault("materia_por_ano", {})[str(ano)] = len(
                materias
            )
            for materia in materias:
                tipo = tipo_por_id.get(materia.get("tipo"), {})
                categoria = classificar(
                    tipo.get("sigla"),
                    tipo.get("descricao"),
                    materia.get("ementa"),
                    config.get("classificacao", {}),
                )
                conexao.execute(
                    """
                    INSERT OR REPLACE INTO materias VALUES
                    (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        slug,
                        materia["id"],
                        materia.get("tipo"),
                        tipo.get("sigla"),
                        tipo.get("descricao"),
                        materia.get("numero"),
                        materia.get("ano"),
                        materia.get("data_apresentacao"),
                        materia.get("ementa"),
                        categoria,
                        f"{cliente.base}/materia/{materia['id']}",
                        _https(materia.get("texto_original")),
                        1 if materia.get("em_tramitacao") else 0,
                    ),
                )
                conexao.execute(
                    "DELETE FROM autorias WHERE cidade_slug = ? "
                    "AND materia_id_oficial = ?",
                    (slug, materia["id"]),
                )
                for autor_id in materia.get("autores") or []:
                    autor = autor_por_id.get(autor_id, {})
                    vereador_id = None
                    if autor.get("tipo") == 1 and autor.get("object_id") in ids_vereadores:
                        vereador_id = autor["object_id"]
                    nome_autor = autor.get("nome") or f"Autor {autor_id}"
                    conexao.execute(
                        "INSERT OR IGNORE INTO autorias VALUES (?, ?, ?, ?, ?)",
                        (slug, materia["id"], autor_id, nome_autor, vereador_id),
                    )
                total_materias += 1
                por_categoria[categoria] = por_categoria.get(categoria, 0) + 1
                rotulo_tipo = tipo.get("descricao") or "Sem tipo"
                por_tipo[rotulo_tipo] = por_tipo.get(rotulo_tipo, 0) + 1
                por_ano[str(ano)] = por_ano.get(str(ano), 0) + 1
            conexao.commit()
        relatorio["materias"] = total_materias
        relatorio["materias_por_categoria"] = por_categoria
        relatorio["materias_por_tipo"] = dict(
            sorted(por_tipo.items(), key=lambda item: -item[1])
        )
        relatorio["materias_por_ano"] = por_ano

        # Sessões da legislatura e presenças dos vereadores atuais.
        sessoes = listar_registrando("sessao", {"legislatura": legislatura_id})
        ids_sessoes = set()
        for sessao in sessoes:
            ids_sessoes.add(sessao["id"])
            conexao.execute(
                "INSERT OR REPLACE INTO sessoes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    slug,
                    sessao["id"],
                    sessao.get("numero"),
                    (sessao.get("__str__") or "").strip(),
                    sessao.get("data_inicio"),
                    sessao.get("hora_inicio"),
                    1 if sessao.get("finalizada") else 0,
                    f"{cliente.base}/sessao/{sessao['id']}",
                    sessao.get("url_video") or None,
                ),
            )
        relatorio["sessoes"] = len(sessoes)

        total_presencas = 0
        for vereador_id in sorted(ids_vereadores):
            try:
                presencas = cliente.listar(
                    endpoints["presenca"], {"parlamentar": vereador_id}
                )
            except RecursoIndisponivel:
                relatorio["limitacoes"].append(
                    "Endpoint de presenças indisponível; presença não exibida."
                )
                break
            for presenca in presencas:
                if presenca.get("sessao_plenaria") in ids_sessoes:
                    conexao.execute(
                        "INSERT OR IGNORE INTO presencas VALUES (?, ?, ?)",
                        (slug, presenca["sessao_plenaria"], vereador_id),
                    )
                    total_presencas += 1
        relatorio["presencas"] = total_presencas
        relatorio["endpoints"]["presenca"] = {
            "caminho": endpoints["presenca"],
            "total": total_presencas,
            "observacao": "somente sessões da legislatura coletada",
        }
        registrar(f"  presenca: {total_presencas} registros")

        relatorio["status"] = "concluida"
    except PararColeta as erro:
        relatorio["status"] = "interrompida"
        relatorio["limitacoes"].append(str(erro))
        raise
    finally:
        relatorio["terminada_em"] = agora_iso()
        relatorio["requisicoes_rede"] = cliente.requisicoes_rede
        relatorio["requisicoes_cache"] = cliente.requisicoes_cache
        conexao.execute(
            "UPDATE coletas SET terminada_em = ?, status = ?, detalhe_json = ? "
            "WHERE id = ?",
            (
                relatorio["terminada_em"],
                relatorio.get("status", "erro"),
                json.dumps(relatorio, ensure_ascii=False),
                coleta_id,
            ),
        )
        conexao.commit()
    return relatorio
