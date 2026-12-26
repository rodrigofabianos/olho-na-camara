"""Conversor mínimo de Markdown para HTML, só para gerar o MANUAL.html.

Suporta o subconjunto usado no nosso manual: títulos, parágrafos, listas,
blocos de código, código inline, negrito e links. Não é um conversor geral.
"""

from __future__ import annotations

import html
import re


def _inline(texto: str) -> str:
    texto = html.escape(texto)
    texto = re.sub(r"`([^`]+)`", r"<code>\1</code>", texto)
    texto = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", texto)
    texto = re.sub(
        r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', texto
    )
    return texto


def markdown_para_html(markdown: str, titulo: str = "Manual") -> str:
    linhas = markdown.splitlines()
    corpo: list[str] = []
    em_codigo = False
    em_lista = False
    paragrafo: list[str] = []

    def fechar_paragrafo() -> None:
        if paragrafo:
            corpo.append(f"<p>{_inline(' '.join(paragrafo))}</p>")
            paragrafo.clear()

    def fechar_lista() -> None:
        nonlocal em_lista
        if em_lista:
            corpo.append("</ul>")
            em_lista = False

    for linha in linhas:
        if linha.strip().startswith("```"):
            fechar_paragrafo()
            fechar_lista()
            corpo.append("</code></pre>" if em_codigo else "<pre><code>")
            em_codigo = not em_codigo
            continue
        if em_codigo:
            corpo.append(html.escape(linha))
            continue
        titulo_md = re.match(r"^(#{1,4})\s+(.*)", linha)
        if titulo_md:
            fechar_paragrafo()
            fechar_lista()
            nivel = len(titulo_md.group(1))
            corpo.append(f"<h{nivel}>{_inline(titulo_md.group(2))}</h{nivel}>")
            continue
        item = re.match(r"^\s*(?:[-*]|\d+\.)\s+(.*)", linha)
        if item:
            fechar_paragrafo()
            if not em_lista:
                corpo.append("<ul>")
                em_lista = True
            corpo.append(f"<li>{_inline(item.group(1))}</li>")
            continue
        if not linha.strip():
            fechar_paragrafo()
            fechar_lista()
            continue
        paragrafo.append(linha.strip())
    fechar_paragrafo()
    fechar_lista()
    if em_codigo:
        corpo.append("</code></pre>")

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:52rem;margin:2rem auto;
padding:0 1rem;line-height:1.6;color:#1d2733}}pre{{background:#f0ede3;padding:1rem;
overflow-x:auto;border-radius:.5rem}}code{{background:#f0ede3;padding:.1rem .3rem;
border-radius:.3rem}}pre code{{background:none;padding:0}}</style>
</head>
<body>
{chr(10).join(corpo)}
</body>
</html>
"""
