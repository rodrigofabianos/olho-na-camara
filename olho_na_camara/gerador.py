"""Gerador do site estático: HTML/CSS/JS próprios, sem dependências.

O site gerado funciona em qualquer hospedagem estática e também abrindo o
arquivo index.html direto no navegador (os dados da busca vão em dados.js,
sem fetch, para não esbarrar em bloqueio de arquivo local).
"""

from __future__ import annotations

import html
import json
import sqlite3
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from .classificacao import ROTULOS
from .texto import agrupar_pedidos_repetidos, normalizar, slugificar

CSS = """
:root{--fundo:#f7f5ef;--cartao:#fff;--texto:#1d2733;--suave:#5a6a7a;
--destaque:#0b6e4f;--destaque2:#f2b705;--borda:#ddd6c4}
*{box-sizing:border-box}
body{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
background:var(--fundo);color:var(--texto);line-height:1.55}
a{color:var(--destaque)}
.cabecalho{background:#123332;color:#fff;padding:2rem 1rem 1.4rem}
.cabecalho .miolo,main,footer .miolo{max-width:64rem;margin:0 auto}
.cabecalho h1{margin:.2rem 0;font-size:1.9rem}
.cabecalho p{color:#cfe3dc;margin:.3rem 0}
main{padding:1rem}
.cartao{background:var(--cartao);border:1px solid var(--borda);border-radius:.8rem;
padding:1rem 1.1rem;margin:1rem 0}
.numeros{display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.8rem}
.numero{background:var(--cartao);border:1px solid var(--borda);border-top:.35rem solid var(--destaque2);
border-radius:.8rem;padding:.8rem;text-align:center}
.numero strong{display:block;font-size:1.7rem}
.numero span{color:var(--suave);font-size:.9rem}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(16rem,1fr));gap:1rem}
.vereador img{width:4.5rem;height:4.5rem;object-fit:cover;border-radius:50%;float:left;margin-right:.8rem}
.vereador h3{margin:.2rem 0}
.etiqueta{display:inline-block;background:#e7f2ec;border-radius:1rem;padding:.05rem .6rem;
font-size:.82rem;margin:.1rem .15rem .1rem 0}
input[type=search]{width:100%;padding:.8rem;font-size:1.05rem;border:2px solid var(--destaque);
border-radius:.6rem}
.resultado{border-bottom:1px solid var(--borda);padding:.6rem 0}
.resultado p{margin:.25rem 0}
.meta{color:var(--suave);font-size:.9rem}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid var(--borda);text-align:left;padding:.45rem .5rem;vertical-align:top}
footer{background:#123332;color:#cfe3dc;padding:1.2rem 1rem;margin-top:2rem}
footer a{color:#fff}
.pular{position:absolute;left:-9999px}
.pular:focus{left:1rem;top:1rem;background:#fff;padding:.5rem;z-index:10}
@media (prefers-color-scheme:dark){
:root{--fundo:#141a1f;--cartao:#1e262e;--texto:#e8eef2;--suave:#a7b6c2;--borda:#33414d}
.etiqueta{background:#24382f}input[type=search]{background:#1e262e;color:#e8eef2}}
"""

JS_BUSCA = """
(function(){
  var campo=document.getElementById('busca');
  var caixa=document.getElementById('resultados');
  var resumo=document.getElementById('resumo-busca');
  if(!campo||!caixa)return;
  function normalizar(t){return (t||'').normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase();}
  var dados=(window.DADOS_MATERIAS||[]).map(function(m){
    m._busca=normalizar(m.ementa+' '+m.tipo+' '+m.autores.join(' ')+' '+m.categoria_rotulo);
    return m;
  });
  function escapar(t){var d=document.createElement('div');d.textContent=t||'';return d.innerHTML;}
  function buscar(){
    var termo=normalizar(campo.value).trim();
    if(termo.length<3){caixa.innerHTML='';resumo.textContent='Digite pelo menos 3 letras: um bairro, uma rua ou uma palavra.';return;}
    var achados=dados.filter(function(m){return m._busca.indexOf(termo)>=0;});
    resumo.textContent=achados.length+' matéria(s) encontrada(s) para "'+campo.value+'". Mostrando até 100, das mais recentes para as mais antigas.';
    caixa.innerHTML=achados.slice(0,100).map(function(m){
      return '<article class="resultado"><p><strong>'+escapar(m.tipo)+' nº '+m.numero+'/'+m.ano+'</strong> '+
      '<span class="etiqueta">'+escapar(m.categoria_rotulo)+'</span></p>'+
      '<p>'+escapar(m.ementa)+'</p>'+
      '<p class="meta">'+escapar(m.data||'')+' · '+escapar(m.autores.join(', ')||'sem autor registrado')+
      ' · <a href="'+m.url_oficial+'">documento oficial no SAPL</a></p></article>';
    }).join('');
  }
  campo.addEventListener('input',buscar);
})();
"""


def _e(texto) -> str:
    return html.escape(str(texto if texto is not None else ""), quote=True)


def _data_br(iso: str | None) -> str:
    if not iso:
        return "sem data"
    try:
        return date.fromisoformat(str(iso)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return str(iso)


def _pagina(titulo: str, corpo: str, config: dict, prefixo: str = "") -> str:
    nome_site = _e(config.get("nome_site", "Olho na Câmara"))
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)} · {nome_site}</title>
<meta name="description" content="Transparência da Câmara de {_e(config['nome'])}/{_e(config['uf'])} com dados públicos oficiais.">
<link rel="stylesheet" href="{prefixo}estilo.css">
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="cabecalho"><div class="miolo">
<p>Transparência municipal · dados públicos oficiais</p>
<h1>{nome_site}</h1>
<p>{_e(config.get('legislatura_rotulo', ''))} · <a href="{prefixo}index.html" style="color:#fff">início</a> ·
<a href="{prefixo}metodologia.html" style="color:#fff">metodologia e fontes</a></p>
</div></header>
<main id="conteudo">
{corpo}
</main>
<footer><div class="miolo">
<p>Site cidadão, sem vínculo com a Câmara. Toda matéria linka o documento oficial no SAPL:
confira na fonte antes de divulgar. Achou um erro? Compare com a ficha oficial e corrija a
configuração ou aguarde a próxima coleta.</p>
<p><a href="{_e(config['url_sapl'])}">SAPL oficial</a> ·
<a href="{_e(config.get('url_camara', '#'))}">site da Câmara</a></p>
</div></footer>
</body>
</html>
"""


def _carregar(conexao: sqlite3.Connection, slug: str) -> dict:
    def linhas(sql: str, parametros=(slug,)) -> list[dict]:
        return [dict(l) for l in conexao.execute(sql, parametros)]

    vereadores = linhas(
        """
        SELECT v.*, p.sigla AS partido_sigla, p.nome AS partido_nome
        FROM vereadores v
        LEFT JOIN partidos p
          ON p.cidade_slug = v.cidade_slug AND p.id_oficial = v.partido_id_oficial
        WHERE v.cidade_slug = ?
        ORDER BY v.nome_parlamentar
        """
    )
    materias = linhas(
        "SELECT * FROM materias WHERE cidade_slug = ? "
        "ORDER BY data_apresentacao DESC, ano DESC, numero DESC"
    )
    autorias = linhas("SELECT * FROM autorias WHERE cidade_slug = ?")
    sessoes = linhas(
        "SELECT * FROM sessoes WHERE cidade_slug = ? ORDER BY data_inicio"
    )
    presencas = linhas("SELECT * FROM presencas WHERE cidade_slug = ?")
    coleta = conexao.execute(
        "SELECT * FROM coletas WHERE cidade_slug = ? AND status = 'concluida' "
        "ORDER BY id DESC LIMIT 1",
        (slug,),
    ).fetchone()

    autores_por_materia: dict[int, list[dict]] = {}
    for autoria in autorias:
        autores_por_materia.setdefault(autoria["materia_id_oficial"], []).append(autoria)
    for materia in materias:
        lista = autores_por_materia.get(materia["id_oficial"], [])
        materia["autores_nomes"] = [a["autor_nome"] for a in lista]
        materia["vereadores_ids"] = [
            a["vereador_id_oficial"] for a in lista if a["vereador_id_oficial"]
        ]

    hoje = date.today().isoformat()
    sessoes_realizadas = [s for s in sessoes if (s["data_inicio"] or "") <= hoje]
    presenca_por_vereador = Counter(p["vereador_id_oficial"] for p in presencas)
    for vereador in vereadores:
        vereador["presencas"] = presenca_por_vereador.get(vereador["id_oficial"], 0)
        vereador["sessoes_total"] = len(sessoes_realizadas)
        vereador["materias"] = [
            m for m in materias if vereador["id_oficial"] in m["vereadores_ids"]
        ]
        vereador["por_categoria"] = Counter(m["categoria"] for m in vereador["materias"])
        vereador["arquivo"] = (
            f"vereadores/{slugificar(vereador['nome_parlamentar'] or '')}"
            f"-{vereador['id_oficial']}.html"
        )
    return {
        "vereadores": vereadores,
        "materias": materias,
        "sessoes": sessoes,
        "sessoes_realizadas": sessoes_realizadas,
        "coleta": dict(coleta) if coleta else None,
    }


def _bloco_subsidio(config: dict, total_vereadores: int) -> str:
    valor = config.get("subsidio_mensal")
    fonte = config.get("subsidio_fonte")
    if not valor or not fonte:
        return ""  # sem fonte oficial, não exibimos estimativa nenhuma
    inicio = date.fromisoformat(str(config.get("data_inicio", "2025-01-01")))
    hoje = date.today()
    meses = (hoje.year - inicio.year) * 12 + (hoje.month - inicio.month) + 1
    total = total_vereadores * float(valor) * meses
    valor_fmt = f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    total_fmt = f"R$ {total:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"""
<section class="cartao"><h2>Subsídios (estimativa)</h2>
<p>Estimativa simples: {total_vereadores} vereadores × {valor_fmt} por mês × {meses} meses
desde {_data_br(inicio.isoformat())} = <strong>{total_fmt}</strong>. Não inclui 13º, férias,
descontos, afastamentos nem suplências. Fonte do valor mensal:
<a href="{_e(fonte)}">{_e(fonte)}</a>.</p></section>"""


def gerar_site(
    config: dict, conexao: sqlite3.Connection, pasta_saida: Path
) -> dict:
    dados = _carregar(conexao, config["slug"])
    vereadores, materias = dados["vereadores"], dados["materias"]
    pasta = pasta_saida / config["slug"]
    (pasta / "vereadores").mkdir(parents=True, exist_ok=True)
    (pasta / "estilo.css").write_text(CSS, encoding="utf-8")

    por_categoria = Counter(m["categoria"] for m in materias)
    pedidos = [m for m in materias if m["categoria"] == "pedidos_bairros"]
    repetidos = agrupar_pedidos_repetidos(pedidos, minimo=3)[:30]
    coleta = dados["coleta"]
    data_coleta = (
        _data_br(coleta["terminada_em"]) if coleta else "coleta ainda não registrada"
    )
    anos = sorted({m["ano"] for m in materias if m["ano"]})

    numeros = "".join(
        f'<div class="numero"><strong>{valor}</strong><span>{rotulo}</span></div>'
        for valor, rotulo in [
            (len(vereadores), "vereadores na legislatura"),
            (len(materias), "matérias coletadas"),
            (por_categoria.get("pedidos_bairros", 0), "pedidos para bairros e ruas"),
            (por_categoria.get("propostas_lei", 0), "propostas de lei e normas"),
            (por_categoria.get("homenagens", 0), "homenagens"),
            (por_categoria.get("perguntas_cobrancas", 0), "perguntas e cobranças"),
            (len(dados["sessoes_realizadas"]), "sessões realizadas registradas"),
        ]
    )

    repetidos_html = ""
    for grupo in repetidos:
        itens = "".join(
            f'<li>{_data_br(m["data_apresentacao"])} — {_e(m["tipo_descricao"])} '
            f'nº {m["numero"]}/{m["ano"]}, de {_e(", ".join(m["autores_nomes"]) or "autor não registrado")}: '
            f'{_e((m["ementa"] or "")[:220])}… '
            f'<a href="{_e(m["url_oficial"])}">documento oficial</a></li>'
            for m in grupo["materias"][:8]
        )
        repetidos_html += f"""
<article class="cartao"><h3>{_e(grupo['local_exibicao'])} — {grupo['total']} pedidos</h3>
<p class="meta">De {_data_br(grupo['primeira_data'])} a {_data_br(grupo['ultima_data'])}.
Pedido repetido não prova que a Prefeitura ignorou: pode ser outro trecho do mesmo lugar.
Leia os documentos antes de concluir.</p><ul>{itens}</ul></article>"""
    if not repetidos_html:
        repetidos_html = "<p>Nenhum local com 3 ou mais pedidos foi identificado nesta coleta.</p>"

    cartoes = ""
    for vereador in vereadores:
        presenca = (
            f"{vereador['presencas']} de {vereador['sessoes_total']} sessões"
            if vereador["sessoes_total"]
            else "presença sem dado nesta coleta"
        )
        etiquetas = "".join(
            f'<span class="etiqueta">{_e(ROTULOS.get(cat, cat))}: {total}</span>'
            for cat, total in sorted(vereador["por_categoria"].items())
        )
        foto = (
            f'<img src="{_e(vereador["foto_url"])}" alt="Foto de {_e(vereador["nome_parlamentar"])}" loading="lazy">'
            if vereador["foto_url"]
            else ""
        )
        cartoes += f"""
<article class="cartao vereador">{foto}
<h3><a href="{_e(vereador['arquivo'])}">{_e(vereador['nome_parlamentar'])}</a></h3>
<p class="meta">{_e(vereador['nome_completo'])} · {_e(vereador['partido_sigla'] or 'partido não registrado no SAPL')}</p>
<p>Presença registrada: <strong>{_e(presenca)}</strong><br>
Matérias como autor ou coautor: <strong>{len(vereador['materias'])}</strong></p>
<p>{etiquetas}</p>
<p><a href="{_e(config['url_sapl'])}/parlamentar/{vereador['id_oficial']}">ficha oficial no SAPL</a></p>
</article>"""

    corpo_index = f"""
<section class="cartao"><h2>O que a Câmara apresentou</h2>
<p>Matérias de {', '.join(str(a) for a in anos) or 'período não coletado'}, lidas do sistema
oficial da Câmara (SAPL). Última coleta concluída: <strong>{_e(data_coleta)}</strong>.
A classificação é uma regra pública e simples — veja a
<a href="metodologia.html">metodologia</a> e confira qualquer número no documento oficial.</p>
<div class="numeros">{numeros}</div></section>
{_bloco_subsidio(config, len(vereadores))}
<section class="cartao"><h2>Busque pelo seu bairro ou rua</h2>
<label for="busca">Bairro, rua ou palavra da ementa</label>
<input type="search" id="busca" placeholder="Ex.: nome do bairro, da rua, limpeza, iluminação"
autocomplete="off">
<p class="meta" id="resumo-busca" aria-live="polite">Digite pelo menos 3 letras.</p>
<div id="resultados"></div></section>
<section><h2>Pedidos que voltam para o mesmo lugar</h2>
<p>Locais citados em 3 ou mais pedidos, agrupados por uma leitura automática da ementa.
É um ponto de partida para ler os documentos, não uma acusação.</p>
{repetidos_html}</section>
<section><h2>Vereadores</h2><div class="grade">{cartoes}</div></section>
<script src="dados.js"></script>
<script>{JS_BUSCA}</script>
"""
    (pasta / "index.html").write_text(
        _pagina("Início", corpo_index, config), encoding="utf-8"
    )

    # Dados da busca em JS (funciona abrindo o arquivo, sem servidor).
    dados_js = [
        {
            "tipo": m["tipo_descricao"],
            "numero": m["numero"],
            "ano": m["ano"],
            "data": _data_br(m["data_apresentacao"]),
            "ementa": m["ementa"],
            "categoria": m["categoria"],
            "categoria_rotulo": ROTULOS.get(m["categoria"], m["categoria"]),
            "autores": m["autores_nomes"],
            "url_oficial": m["url_oficial"],
        }
        for m in materias
    ]
    (pasta / "dados.js").write_text(
        "window.DADOS_MATERIAS = "
        + json.dumps(dados_js, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )

    # Página de cada vereador.
    for vereador in vereadores:
        linhas = "".join(
            f"<tr><td>{_data_br(m['data_apresentacao'])}</td>"
            f"<td>{_e(m['tipo_descricao'])} nº {m['numero']}/{m['ano']}</td>"
            f"<td>{_e(ROTULOS.get(m['categoria'], m['categoria']))}</td>"
            f"<td>{_e(m['ementa'])} "
            f'<a href="{_e(m["url_oficial"])}">documento oficial</a></td></tr>'
            for m in vereador["materias"]
        )
        presenca = (
            f"{vereador['presencas']} de {vereador['sessoes_total']} sessões realizadas registradas"
            if vereador["sessoes_total"]
            else "sem dado de presença nesta coleta"
        )
        corpo = f"""
<section class="cartao"><h2>{_e(vereador['nome_parlamentar'])}</h2>
<p>{_e(vereador['nome_completo'])} · {_e(vereador['partido_sigla'] or 'partido não registrado')}
{_e('(' + vereador['partido_nome'] + ')') if vereador['partido_nome'] else ''}</p>
<p>Presença registrada: <strong>{_e(presenca)}</strong>. Presença é o registro do SAPL;
faltas justificadas e licenças devem ser conferidas nas atas oficiais.</p>
<p>Matérias como autor ou coautor nesta coleta: <strong>{len(vereador['materias'])}</strong> —
{', '.join(f"{ROTULOS.get(c, c)}: {n}" for c, n in sorted(vereador['por_categoria'].items())) or 'nenhuma'}.</p>
<p><a href="{_e(config['url_sapl'])}/parlamentar/{vereador['id_oficial']}">Ficha oficial no SAPL</a></p>
</section>
<section class="cartao"><h2>Matérias</h2>
<table><thead><tr><th>Data</th><th>Matéria</th><th>Categoria</th><th>Ementa</th></tr></thead>
<tbody>{linhas or '<tr><td colspan="4">Nenhuma matéria coletada.</td></tr>'}</tbody></table>
</section>"""
        (pasta / vereador["arquivo"]).write_text(
            _pagina(vereador["nome_parlamentar"] or "Vereador", corpo, config, "../"),
            encoding="utf-8",
        )

    # Metodologia: regra pública, fontes e limitações.
    regras_html = ""
    for regra in config.get("classificacao", {}).get("regras", []):
        regras_html += (
            f"<li><strong>{_e(ROTULOS.get(regra['categoria'], regra['categoria']))}</strong>: "
            f"tipos {_e(', '.join(regra.get('tipos_sigla', [])) or '—')}; "
            f"palavras na ementa: {_e(', '.join(regra.get('palavras_chave', [])) or '—')}.</li>"
        )
    corpo_metodologia = f"""
<section class="cartao"><h2>Metodologia e fontes</h2>
<h3>De onde vêm os dados</h3>
<p>Tudo é lido da API pública do SAPL da Câmara de {_e(config['nome'])}/{_e(config['uf'])}
(<a href="{_e(config['url_sapl'])}">{_e(config['url_sapl'])}</a>), o sistema oficial do processo
legislativo. Nada é digitado à mão. Última coleta concluída: {_e(data_coleta)}.
Site da Câmara: <a href="{_e(config.get('url_camara', '#'))}">{_e(config.get('url_camara', ''))}</a>.</p>
<h3>Como as matérias são classificadas</h3>
<p>Uma regra simples e igual para todos, avaliada nesta ordem; a primeira que casar decide.
Palavras-chave são comparadas sem acentos, na ementa. Classificação automática erra às vezes:
abra o documento oficial antes de tirar conclusões.</p>
<ol>{regras_html}</ol>
<p>O que não casa com nenhuma regra entra em “Outros documentos”.</p>
<h3>Pedidos repetidos</h3>
<p>O agrupamento lê a ementa procurando “bairro”, “rua”, “avenida” e termos parecidos, e junta
pedidos que citam o mesmo nome. É uma heurística de texto, não geocodificação: grafias diferentes
podem separar o mesmo lugar, e o mesmo nome pode ser trechos diferentes. Pedido repetido não prova
que a Prefeitura ignorou o anterior; o SAPL também não informa, por si só, se o pedido foi atendido.</p>
<h3>Presença</h3>
<p>Presença é a contagem de registros de presença do SAPL nas sessões da legislatura já realizadas.
Justificativas, licenças e substituições por suplente precisam ser conferidas nas atas oficiais.</p>
<h3>Limitações</h3>
<ul>
<li>Se a Câmara corrigir um registro no SAPL, o número daqui muda na próxima coleta.</li>
<li>Matérias sem autor registrado no SAPL aparecem sem autor; coautoria conta para cada autor.</li>
<li>Este site mostra o que foi apresentado, não o resultado final de cada pedido ou projeto.</li>
<li>Dados pessoais exibidos são apenas os públicos de agentes públicos no exercício do mandato,
publicados pela própria Câmara.</li>
</ul>
</section>"""
    (pasta / "metodologia.html").write_text(
        _pagina("Metodologia e fontes", corpo_metodologia, config), encoding="utf-8"
    )

    return {
        "pasta": str(pasta),
        "vereadores": len(vereadores),
        "materias": len(materias),
        "por_categoria": dict(por_categoria),
        "repetidos": len(repetidos),
        "data_coleta": data_coleta,
        "gerado_em": datetime.now().isoformat(timespec="seconds"),
    }
