"""HF261 synthetic tests. No network, credentials, installs or customer data."""
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from diagnosticar_backup_wsl_hf261 import diagnosticar_hf261


@unittest.skipUnless(os.name == "posix", "Linux/WSL-only permission tests")
class TestHF261(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.root.chmod(0o700)
        self.config = self.root / "rclone.conf"
        self.folder_id = "fictitiousFolder2026XYZ"
        self.config.write_text(
            "[alphafestdrive]\ntype = drive\n"
            "root_folder_id = " + self.folder_id + "\n"
            "client_id = teste-publico-oauth.apps.googleusercontent.com\n",
            encoding="utf-8",
        )
        self.config.chmod(0o600)
        self.env = {
            "RCLONE_CONFIG": str(self.config),
            "ALPHAFEST_BACKUP_DRIVE_FOLDER_ID": self.folder_id,
        }

    def diagnostic(self, env=None, which=None, platform_name="linux"):
        with patch.dict(os.environ, self.env if env is None else env, clear=True):
            return diagnosticar_hf261(which=which or (lambda _: "/ficticio/bin"), platform_name=platform_name)

    def test_status_ok_nao_significa_backup_ou_login(self):
        r = self.diagnostic()
        self.assertEqual(r["status"], "ok")
        self.assertTrue(r["preflight_local_ok"])
        self.assertFalse(r["conexao_drive_realizada"])
        self.assertFalse(r["dados_reais_acessados"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertEqual(r["conta_google_autenticada"], "nao_verificado")
        self.assertEqual(r["checks"]["chave_age_permanente_guardada_offline"], "nao_verificado")
        self.assertNotIn(str(self.config), str(r))
        self.assertNotIn(self.folder_id, str(r))
        self.assertNotIn("oauth.apps.googleusercontent.com", str(r))

    def test_wsl_ausente_bloqueia(self):
        r = self.diagnostic(platform_name="win32")
        self.assertEqual(r["status"], "bloqueado")
        self.assertEqual(r["checks"]["ambiente_linux_wsl"], "bloqueado")

    def test_faltam_ferramentas(self):
        r = self.diagnostic(which=lambda _: None)
        self.assertEqual(r["status"], "pendente")
        self.assertEqual(r["checks"]["age_instalado"], "pendente")
        self.assertEqual(r["checks"]["rclone_instalado"], "pendente")

    def test_sem_configuracao(self):
        r = self.diagnostic(env={})
        self.assertFalse(r["preflight_local_ok"])
        self.assertEqual(r["checks"]["configuracao_rclone_privada"], "pendente")

    def test_credencial_com_permissao_publica_rejeitada(self):
        self.config.chmod(0o644)
        r = self.diagnostic()
        self.assertEqual(r["checks"]["configuracao_rclone_privada"], "bloqueado")

    def test_remote_com_destino_incorreto(self):
        r = self.diagnostic(env=dict(self.env, ALPHAFEST_BACKUP_DRIVE_FOLDER_ID="OutraPastaFicticia2026"))
        self.assertEqual(r["checks"]["pasta_drive_validada_em_arquivo_local"], "bloqueado")
        self.assertFalse(r["preflight_local_ok"])

    def test_config_armazenada_em_git(self):
        (self.root / ".git").mkdir()
        r = self.diagnostic()
        self.assertEqual(r["checks"]["configuracao_rclone_privada"], "bloqueado")

    def test_config_link_simbolico_rejeitado(self):
        outside = self.root / "referencia.conf"
        self.config.rename(outside)
        self.config.symlink_to(outside)
        r = self.diagnostic()
        self.assertEqual(r["checks"]["configuracao_rclone_privada"], "bloqueado")


if __name__ == "__main__":
    unittest.main()
