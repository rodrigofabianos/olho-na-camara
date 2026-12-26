"""Classificação transparente e configurável das matérias legislativas.

A regra mora no JSON da cidade (campo "classificacao"): uma lista ordenada de
regras com siglas de tipo e palavras-chave da ementa. A primeira regra que
casar decide. Nada de modelo opaco: qualquer pessoa pode ler a regra no site,
na página de metodologia, e conferir matéria por matéria no SAPL oficial.
"""

from __future__ import annotations

from .texto import normalizar

ROTULOS = {
    "pedidos_bairros": "Pedidos para bairros e ruas",
    "homenagens": "Homenagens",
    "propostas_lei": "Propostas de lei e normas",
    "perguntas_cobrancas": "Perguntas e cobranças",
    "outros": "Outros documentos",
}


def classificar(
    tipo_sigla: str | None,
    tipo_descricao: str | None,
    ementa: str | None,
    config_classificacao: dict,
) -> str:
    sigla = (tipo_sigla or "").strip().upper()
    texto = normalizar(f"{tipo_descricao or ''} {ementa or ''}")
    for regra in config_classificacao.get("regras", []):
        siglas = [s.upper() for s in regra.get("tipos_sigla", [])]
        if sigla and sigla in siglas:
            return regra["categoria"]
        for palavra in regra.get("palavras_chave", []):
            if normalizar(palavra) in texto:
                return regra["categoria"]
    return config_classificacao.get("categoria_padrao", "outros")
