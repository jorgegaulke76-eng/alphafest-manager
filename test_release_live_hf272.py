"""HF272: a versão do rodapé é atualizada em cada rerun do app.

Não importa app.py nem lê credenciais, banco, pedidos ou rede.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import json
import config


class TestReleaseAoVivoHF272(TestCase):
    def test_arquivo_mudou_sem_reimportar_config(self):
        with TemporaryDirectory() as raiz:
            arquivo = Path(raiz) / "VERSAO.txt"
            arquivo.write_text("teste-HF267\n", encoding="utf-8")
            with patch.object(config, "_VERSION_FILE", arquivo):
                self.assertEqual(config._read_app_version(), "teste-HF267")
                arquivo.write_text("teste-HF272\n", encoding="utf-8")
                self.assertEqual(config._read_app_version(), "teste-HF272")

    def test_aplicativo_liga_leitura_atualizada_antes_do_rodape_e_publicacao(self):
        fonte = (Path(__file__).parent / "app.py").read_text(encoding="utf-8")
        dinamica = "APP_VERSION = _release_read_version_live()"
        exibicao = "VERSAO_APP = APP_VERSION"
        self.assertEqual(fonte.count(dinamica), 1)
        self.assertEqual(fonte.count("APP_RELEASE_DISPLAY = _release_read_display_live()"), 1)
        self.assertLess(fonte.index(dinamica), fonte.index(exibicao))
        self.assertIn('st.caption(f"Versão {VERSAO_APP}")', fonte)
        self.assertIn("versao_manager=APP_VERSION", fonte)


if __name__ == "__main__":
    import unittest
    unittest.main()
