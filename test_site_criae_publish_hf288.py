"""HF288: suíte do pré-publicador e prévia comercial Criaê."""
from __future__ import annotations

import io
import json
from pathlib import Path
import unittest
import zipfile

from site_alphafest.site_criae_hf285_service import criae_page, inject_criae_home
from site_alphafest.site_criae_publish_gate_hf288 import (
    PAGINAS_OBRIGATORIAS_HF288,
    validar_pacote_criae_hf288,
)
from site_alphafest.site_preview_hf280_service import gerar_preview_criae_hf288
from site_alphafest.site_production_service import gerar_pacote_producao


HOME_MINIMA = (
    '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head>'
    '<body><header class="header">AlphaFest</header>'
    '<nav class="site-nav"><div class="site-nav-in">'
    '<a href="/">Início</a><a href="/estudio-3d/">Estúdio 3D</a></div></nav>'
    '<main class="main" id="produtos"><h1>Catálogo</h1>'
    '<div id="galeria">Galeria AlphaFest</div></main></body></html>'
)


class TestCriaeGateHF288(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = gerar_pacote_producao(
            inject_criae_home(HOME_MINIMA),
            total_produtos=1,
            dicas_whatsapp="11972949533",
            corporate_products=[],
            dicas_content=[],
            posts_content=[],
        )

    def test_pacote_completo_valido(self):
        resumo = validar_pacote_criae_hf288(
            self.original, total_produtos=1, exigir_galeria=True
        )
        self.assertTrue(resumo["ok"])
        self.assertTrue(resumo["sitemap_criae"])
        self.assertTrue(resumo["estudio_3d_no_menu"])
        self.assertEqual(resumo["produtos_snapshot"], 1)
        self.assertGreaterEqual(resumo["arquivos_gerados"], len(PAGINAS_OBRIGATORIAS_HF288))

    def test_nao_publicar_zero_produtos_ou_snapshot_diferente(self):
        for total in (0, 2):
            with self.subTest(total=total), self.assertRaises(ValueError):
                validar_pacote_criae_hf288(self.original, total_produtos=total)

    def test_piso_de_catalogo_bloqueia_reducao_acidental(self):
        with self.assertRaisesRegex(ValueError, "piso de segurança"):
            validar_pacote_criae_hf288(
                self.original, total_produtos=1, minimo_produtos=80,
            )
        self.assertTrue(validar_pacote_criae_hf288(
            self.original, total_produtos=1, minimo_produtos=1,
        )["ok"])

    def test_zip_invalido_bloqueado(self):
        with self.assertRaises(ValueError):
            validar_pacote_criae_hf288(b"nao-zip" * 20, total_produtos=1)

    def _modificar(self, alvo, transformar):
        with zipfile.ZipFile(io.BytesIO(self.original)) as origem:
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as dest:
                for item in origem.infolist():
                    conteudo = origem.read(item.filename)
                    if item.filename == alvo:
                        conteudo = transformar(conteudo)
                    dest.writestr(item, conteudo)
        return buffer.getvalue()

    def test_falta_criae_no_sitemap_bloqueia(self):
        broken = self._modificar("sitemap.xml", lambda x: x.replace(
            b"https://alphafest.com.br/criae/", b"https://alphafest.com.br/nao-existe/"
        ))
        with self.assertRaisesRegex(ValueError, "sitemap"):
            validar_pacote_criae_hf288(broken, total_produtos=1)

    def test_falta_historinha_bloqueia(self):
        broken = self._modificar("criae/index.html", lambda x: x.replace(
            "Uma ideia, infinitas histórias.".encode("utf-8"), b""
        ))
        with self.assertRaisesRegex(ValueError, "incompleta"):
            validar_pacote_criae_hf288(broken, total_produtos=1)

    def test_falta_home_com_link_bloqueia(self):
        broken = self._modificar("index.html", lambda x: x.replace(
            b'id="criae-alphafest"', b'id="sem-criae"'
        ))
        with self.assertRaisesRegex(ValueError, "Home"):
            validar_pacote_criae_hf288(broken, total_produtos=1)

    def test_estudio_3d_precisa_de_um_link_real_no_menu(self):
        link = '<a href="/estudio-3d/">Estúdio 3D</a>'.encode("utf-8")
        for nome, transformacao in (
            ("ausente", lambda x: x.replace(link, b"")),
            ("duplicado", lambda x: x.replace(link, link + link)),
            ("fora do menu", lambda x: x.replace(link, b"").replace(
                b"</nav>", b"</nav>" + link, 1)),
            ("comentado", lambda x: x.replace(link, b"<!--" + link + b"-->")),
        ):
            with self.subTest(caso=nome):
                broken = self._modificar("index.html", transformacao)
                with self.assertRaisesRegex(ValueError, "cabeçalho.*Estúdio 3D"):
                    validar_pacote_criae_hf288(broken, total_produtos=1)

    def test_sem_galeria_bloqueia_quando_esperada(self):
        broken = self._modificar("index.html", lambda x: x.replace(
            b"Galeria AlphaFest", b"sem fotos"
        ).replace(b'id="galeria"', b'id="sem-fotos"'))
        with self.assertRaisesRegex(ValueError, "Galeria"):
            validar_pacote_criae_hf288(broken, total_produtos=1, exigir_galeria=True)

    def test_preview_do_manager_igual_a_pagina_publica(self):
        page = gerar_preview_criae_hf288(HOME_MINIMA, {"whatsapp_catalogo": "11972949533"})
        self.assertIn("PRÉVIA INTERNA · CRIAÊ · NÃO PUBLICADA", page)
        self.assertIn("Uma ideia, infinitas histórias.", page)
        self.assertIn('id="historia"', page)
        self.assertIn('alt="Logotipo oficial Criaê', page)
        self.assertIn('class="ac-mascote"', page)
        self.assertIn('href="https://wa.me/5511972949533', page)

    def test_app_mostra_criae_e_protege_publicacao(self):
        app = (Path(__file__).resolve().parent / "app.py").read_text(encoding="utf-8")
        self.assertIn('"🎨 Criaê"', app)
        self.assertIn("_site_preview_criae_hf288(", app)
        self.assertIn("and not _cf_erro_criae_hf288", app)
        self.assertIn("total_produtos=_site_payload_fresco_hf53", app)
        self.assertGreaterEqual(app.count("minimo_produtos=80"), 2)
        self.assertIn("_site_validar_pacote_criae_hf288(", app)


if __name__ == "__main__":
    unittest.main()
