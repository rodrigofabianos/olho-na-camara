"""Banco SQLite próprio, com chaves naturais por cidade + id oficial do SAPL.

Várias cidades podem morar no mesmo arquivo: toda tabela de dados carrega
`cidade_slug` e o id que a matéria/vereador tem no SAPL daquela cidade.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

# Migrações simples e numeradas. Para evoluir o esquema, acrescente uma nova
# tupla (versão, SQL) sem editar as antigas.
MIGRACOES: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE IF NOT EXISTS cidades (
            slug TEXT PRIMARY KEY,
            nome TEXT NOT NULL,
            uf TEXT NOT NULL,
            url_camara TEXT,
            url_sapl TEXT NOT NULL,
            legislatura_rotulo TEXT,
            config_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS partidos (
            cidade_slug TEXT NOT NULL,
            id_oficial INTEGER NOT NULL,
            sigla TEXT,
            nome TEXT,
            PRIMARY KEY (cidade_slug, id_oficial)
        );
        CREATE TABLE IF NOT EXISTS vereadores (
            cidade_slug TEXT NOT NULL,
            id_oficial INTEGER NOT NULL,
            nome_completo TEXT,
            nome_parlamentar TEXT,
            partido_id_oficial INTEGER,
            foto_url TEXT,
            email TEXT,
            votos_recebidos INTEGER,
            titular INTEGER,
            ativo INTEGER,
            PRIMARY KEY (cidade_slug, id_oficial)
        );
        CREATE TABLE IF NOT EXISTS tipos_materia (
            cidade_slug TEXT NOT NULL,
            id_oficial INTEGER NOT NULL,
            sigla TEXT,
            descricao TEXT,
            PRIMARY KEY (cidade_slug, id_oficial)
        );
        CREATE TABLE IF NOT EXISTS materias (
            cidade_slug TEXT NOT NULL,
            id_oficial INTEGER NOT NULL,
            tipo_id_oficial INTEGER,
            tipo_sigla TEXT,
            tipo_descricao TEXT,
            numero INTEGER,
            ano INTEGER,
            data_apresentacao TEXT,
            ementa TEXT,
            categoria TEXT,
            url_oficial TEXT,
            texto_original_url TEXT,
            em_tramitacao INTEGER,
            PRIMARY KEY (cidade_slug, id_oficial)
        );
        CREATE INDEX IF NOT EXISTS idx_materias_cidade_ano
            ON materias (cidade_slug, ano);
        CREATE INDEX IF NOT EXISTS idx_materias_cidade_categoria
            ON materias (cidade_slug, categoria);
        CREATE TABLE IF NOT EXISTS autorias (
            cidade_slug TEXT NOT NULL,
            materia_id_oficial INTEGER NOT NULL,
            autor_id_oficial INTEGER,
            autor_nome TEXT,
            vereador_id_oficial INTEGER,
            PRIMARY KEY (cidade_slug, materia_id_oficial, autor_nome)
        );
        CREATE TABLE IF NOT EXISTS sessoes (
            cidade_slug TEXT NOT NULL,
            id_oficial INTEGER NOT NULL,
            numero INTEGER,
            rotulo TEXT,
            data_inicio TEXT,
            hora_inicio TEXT,
            finalizada INTEGER,
            url_oficial TEXT,
            url_video TEXT,
            PRIMARY KEY (cidade_slug, id_oficial)
        );
        CREATE TABLE IF NOT EXISTS presencas (
            cidade_slug TEXT NOT NULL,
            sessao_id_oficial INTEGER NOT NULL,
            vereador_id_oficial INTEGER NOT NULL,
            PRIMARY KEY (cidade_slug, sessao_id_oficial, vereador_id_oficial)
        );
        CREATE TABLE IF NOT EXISTS coletas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cidade_slug TEXT NOT NULL,
            iniciada_em TEXT NOT NULL,
            terminada_em TEXT,
            status TEXT NOT NULL,
            detalhe_json TEXT
        );
        """,
    ),
]


def conectar(caminho: Path) -> sqlite3.Connection:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    migrar(conexao)
    return conexao


def migrar(conexao: sqlite3.Connection) -> None:
    conexao.execute(
        "CREATE TABLE IF NOT EXISTS esquema_versao (versao INTEGER PRIMARY KEY)"
    )
    aplicadas = {
        linha[0] for linha in conexao.execute("SELECT versao FROM esquema_versao")
    }
    for versao, sql in MIGRACOES:
        if versao not in aplicadas:
            conexao.executescript(sql)
            conexao.execute(
                "INSERT INTO esquema_versao (versao) VALUES (?)", (versao,)
            )
    conexao.commit()


def salvar_cidade(conexao: sqlite3.Connection, config: dict) -> None:
    conexao.execute(
        """
        INSERT INTO cidades (slug, nome, uf, url_camara, url_sapl,
                             legislatura_rotulo, config_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(slug) DO UPDATE SET
            nome=excluded.nome, uf=excluded.uf, url_camara=excluded.url_camara,
            url_sapl=excluded.url_sapl,
            legislatura_rotulo=excluded.legislatura_rotulo,
            config_json=excluded.config_json
        """,
        (
            config["slug"],
            config["nome"],
            config["uf"],
            config.get("url_camara"),
            config["url_sapl"],
            config.get("legislatura_rotulo"),
            json.dumps(config, ensure_ascii=False),
        ),
    )
