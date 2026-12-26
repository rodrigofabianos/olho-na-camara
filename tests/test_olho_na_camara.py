"""Testes com dados FICTÍCIOS, só para validar a lógica. Nenhum dado real aqui."""

import base64
import copy
import json
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from olho_na_camara import banco, cli, gerador
from olho_na_camara.classificacao import classificar
from olho_na_camara.texto import (
    agrupar_pedidos_repetidos,
    extrair_locais,
    normalizar,
    slugificar,
)

CONFIG = json.loads(
    (
        Path(__file__).resolve().parent.parent
        / "config"
        / "cidades"
        / "para-de-minas.json"
    ).read_text(encoding="utf-8")
)
REGRAS = CONFIG["classificacao"]


class TestTexto(unittest.TestCase):
    def test_normalizar_remove_acentos(self):
        self.assertEqual(normalizar("Pará de Minas  É"), "para de minas e")

    def test_slugificar(self):
        self.assertEqual(slugificar("Camila Mão Amiga"), "camila-mao-amiga")

    def test_extrair_locais(self):
        ementa = (
            "Solicita limpeza na rua das Flores, bairro Jardim Azul, "
            "em frente à escola."
        )
        locais = extrair_locais(ementa)
        self.assertIn("rua das flores", locais)
        self.assertIn("bairro jardim azul", locais)

    def test_agrupar_repetidos(self):
        materias = [
            {
                "ementa": f"Pedido fictício {i} de limpeza na rua das Flores, bairro Centro.",
                "autores_nomes": ["Vereadora Fictícia"],
                "data_apresentacao": f"2025-0{i}-10",
            }
            for i in (1, 2, 3)
        ] + [
            {
                "ementa": "Pedido fictício único na avenida Sol.",
                "autores_nomes": ["Vereador Fictício"],
                "data_apresentacao": "2025-04-10",
            }
        ]
        grupos = agrupar_pedidos_repetidos(materias, minimo=3)
        # "rua das flores" e "bairro centro" são dois locais citados 3 vezes.
        self.assertEqual(len(grupos), 2)
        self.assertTrue(all(g["total"] == 3 for g in grupos))


class TestClassificacao(unittest.TestCase):
    def test_pedido_bairro(self):
        self.assertEqual(
            classificar("REQ", "Requerimento", "Solicita tapa-buraco na rua X", REGRAS),
            "pedidos_bairros",
        )
        self.assertEqual(
            classificar("IND", "Indicação", "Indica melhoria na praça Y", REGRAS),
            "pedidos_bairros",
        )

    def test_homenagem_por_tipo_e_por_ementa(self):
        self.assertEqual(
            classificar("MOC", "Moção", "Moção de aplauso fictícia", REGRAS),
            "homenagens",
        )
        # Projeto de lei de denominação é homenagem, não proposta de lei comum.
        self.assertEqual(
            classificar(
                "PLO",
                "Projeto de Lei Ordinária",
                "Dispõe sobre a denominação de via pública fictícia",
                REGRAS,
            ),
            "homenagens",
        )

    def test_pergunta_e_cobranca(self):
        self.assertEqual(
            classificar(
                "REQ",
                "Requerimento",
                "Solicita informações sobre o contrato fictício",
                REGRAS,
            ),
            "perguntas_cobrancas",
        )

    def test_proposta_de_lei(self):
        self.assertEqual(
            classificar(
                "PLO", "Projeto de Lei Ordinária", "Institui o programa fictício", REGRAS
            ),
            "propostas_lei",
        )

    def test_outros(self):
        self.assertEqual(
            classificar("ARO", "Ata de Reunião Ordinária", "Ata fictícia", REGRAS),
            "outros",
        )
        self.assertEqual(
            classificar("XYZ", "Tipo desconhecido", "Nada fictício", REGRAS),
            "outros",
        )


class TestBanco(unittest.TestCase):
    def test_esquema_e_chaves_por_cidade(self):
        conexao = sqlite3.connect(":memory:")
        conexao.row_factory = sqlite3.Row
        banco.migrar(conexao)
        tabelas = {
            linha[0]
            for linha in conexao.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        for esperada in (
            "cidades", "vereadores", "partidos", "materias", "autorias",
            "sessoes", "presencas", "coletas",
        ):
            self.assertIn(esperada, tabelas)
        # Mesmo id oficial em cidades diferentes não colide.
        for slug in ("cidade-ficticia-a", "cidade-ficticia-b"):
            conexao.execute(
                "INSERT INTO materias (cidade_slug, id_oficial, ementa) VALUES (?, 1, 'fictícia')",
                (slug,),
            )
        total = conexao.execute("SELECT COUNT(*) FROM materias").fetchone()[0]
        self.assertEqual(total, 2)


class TestBancoDemonstracaoB64(unittest.TestCase):
    def test_restaura_banco_da_copia_em_texto(self):
        conteudo_ficticio = b"banco ficticio de teste"
        with tempfile.TemporaryDirectory() as temporaria:
            raiz = Path(temporaria)
            (raiz / "dados").mkdir()
            (raiz / "dados" / "olho-na-camara.sqlite3.b64").write_text(
                base64.encodebytes(conteudo_ficticio).decode("ascii"),
                encoding="ascii",
            )
            cli._restaurar_banco_demonstracao(raiz)
            restaurado = raiz / "dados" / "olho-na-camara.sqlite3"
            self.assertEqual(restaurado.read_bytes(), conteudo_ficticio)
            # Segunda chamada não sobrescreve um banco já existente.
            restaurado.write_bytes(b"banco local mais novo")
            cli._restaurar_banco_demonstracao(raiz)
            self.assertEqual(restaurado.read_bytes(), b"banco local mais novo")


class TestSiteSubcaminho(unittest.TestCase):
    """O GitHub Pages serve o site de usuario.github.io/repositorio/.

    Nenhum link ou asset interno pode ser absoluto (começar com "/"),
    senão ele aponta para a raiz do domínio e quebra.
    """

    def test_links_internos_sao_relativos(self):
        config = copy.deepcopy(CONFIG)
        config["slug"] = "cidade-ficticia"
        conexao = sqlite3.connect(":memory:")
        conexao.row_factory = sqlite3.Row
        banco.migrar(conexao)
        with tempfile.TemporaryDirectory() as temporaria:
            resultado = gerador.gerar_site(config, conexao, Path(temporaria))
            pasta = Path(resultado["pasta"])
            paginas = sorted(pasta.rglob("*.html"))
            self.assertTrue(paginas)
            for pagina in paginas:
                conteudo = pagina.read_text(encoding="utf-8")
                absolutos = re.findall(r'(?:href|src)="/[^"]*"', conteudo)
                self.assertEqual(
                    absolutos,
                    [],
                    f"{pagina.name} tem link interno absoluto: {absolutos}",
                )
            indice = (pasta / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="estilo.css"', indice)
            self.assertIn('src="dados.js"', indice)


if __name__ == "__main__":
    unittest.main()
