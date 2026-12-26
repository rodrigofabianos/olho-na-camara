"""Normalização de texto, busca e extração heurística de logradouros/bairros."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter, defaultdict


def normalizar(texto: str | None) -> str:
    """Minúsculas, sem acentos, espaços colapsados. Base de busca e classificação."""
    if not texto:
        return ""
    decomposto = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", sem_acento.lower()).strip()


def slugificar(texto: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", normalizar(texto)).strip("-")
    return base or "sem-nome"


# Heurística simples e documentada: procura "bairro X", "rua X", "avenida X" etc.
# na ementa e corta no primeiro delimitador comum. Não é geocodificação e pode
# errar; o site avisa isso e linka sempre o documento oficial.
_PADRAO_LOCAL = re.compile(
    r"\b(bairro|rua|avenida|av\.|praca|estrada|rodovia|travessa|alameda|beco|"
    r"loteamento|comunidade|distrito|vila|parque|jardim)\s+"
    r"([a-z0-9][a-z0-9 .'-]{2,60}?)(?=\s*(?:,|;|\.|\(|\)| - | no bairro| na rua|"
    r" em frente| proximo| esquina| entre | trecho| altura| neste municipio|$))",
    re.IGNORECASE,
)

# Termos que aparecem depois de "bairro/rua" mas não são nome de lugar.
_PARADAS = {"da cidade", "do municipio", "central", "sede"}


def extrair_locais(ementa: str | None) -> list[str]:
    """Retorna chaves normalizadas de locais citados, ex.: 'rua francisco cecilio'."""
    texto = normalizar(ementa)
    locais: list[str] = []
    for tipo, nome in _PADRAO_LOCAL.findall(texto):
        nome = re.sub(r"\s+", " ", nome).strip(" .'-")
        # Corta rabos frequentes que não fazem parte do nome.
        nome = re.split(
            r"\s+(?:para|que|com|sem|onde|localizad\w*|situad\w*|neste|nesta)\b",
            nome,
        )[0].strip()
        if len(nome) < 3 or nome in _PARADAS:
            continue
        tipo = "avenida" if tipo == "av." else tipo
        chave = f"{tipo} {nome}"
        if chave not in locais:
            locais.append(chave)
    return locais


def agrupar_pedidos_repetidos(materias: list[dict], minimo: int = 3) -> list[dict]:
    """Agrupa matérias (dicts com ementa/autores/data) por local extraído.

    Só entram locais com pelo menos `minimo` pedidos. Repetição é sinal para
    ler os documentos, não prova de que o pedido foi ignorado.
    """
    por_local: dict[str, list[dict]] = defaultdict(list)
    for materia in materias:
        for local in extrair_locais(materia.get("ementa")):
            por_local[local].append(materia)

    grupos = []
    for local, itens in por_local.items():
        if len(itens) < minimo:
            continue
        autores = Counter()
        for item in itens:
            for autor in item.get("autores_nomes") or []:
                autores[autor] += 1
        datas = sorted(i["data_apresentacao"] for i in itens if i.get("data_apresentacao"))
        grupos.append(
            {
                "local": local,
                "local_exibicao": local.title(),
                "total": len(itens),
                "primeira_data": datas[0] if datas else None,
                "ultima_data": datas[-1] if datas else None,
                "autores": autores.most_common(5),
                "materias": sorted(
                    itens,
                    key=lambda i: i.get("data_apresentacao") or "",
                    reverse=True,
                ),
            }
        )
    return sorted(grupos, key=lambda g: (-g["total"], g["local"]))
