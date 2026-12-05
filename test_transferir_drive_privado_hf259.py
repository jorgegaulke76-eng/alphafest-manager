"""HF259 - synthetic tests: no Drive network and no real credentials."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

# Scripts HF190/HF191 use sibling imports when executed as CLI.
sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from scripts.transferir_drive_privado_hf259 import preparar_envio_hf259


@unittest.skipUnless(os.name == "posix", "Private Linux/WSL executor required")
class HF259Tests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root = Path(self.t.name)
        self.root.chmod(0o700)
        self.package = self.root / "pacote"
        self.package.mkdir(mode=0o700)
        self.config = self.root / "rclone.conf"
        self.folder_id = "fictitiousFolder2026XYZ"
        self.config.write_text(
            "[alphafestdrive]\ntype = drive\nroot_folder_id = " + self.folder_id +
            "\nclient_id = teste-publico-oauth.apps.googleusercontent.com\n",
            encoding="ascii",
        )
        self.config.chmod(0o600)
        records = []
        for name, role, extra in [
            ("postgres.age", "postgres", {"app_data_rows": 1}),
            ("bucket.age", "storage", {"bucket": "ficticio", "objetos": 2}),
        ]:
            data = b"age-encryption.org/v1\nsynthetic-placeholder-" + name.encode()
            p = self.package / name
            p.write_bytes(data)
            p.chmod(0o600)
            records.append({"tipo": role, "arquivo": name, "bytes": len(data),
                            "sha256": hashlib.sha256(data).hexdigest(), **extra})
        payload = json.dumps({"versao": 1, "arquivos": records}).encode()
        manifest = self.package / "manifesto.json"
        manifest.write_bytes(payload)
        manifest.chmod(0o600)
        self.key = bytes(range(32))
        mac = self.package / "manifesto.hmac"
        mac.write_text(hmac.new(self.key, payload, hashlib.sha256).hexdigest() + "\n", encoding="ascii")
        mac.chmod(0o600)
        self.snapshot = "AF-20261204T210000Z-1234abcd"
        self.params = {"buckets": 1, "objetos": 2, "app_rows": 1}
        self.env = dict(os.environ)
        self.env.pop("CI", None)
        self.env.pop("GITHUB_ACTIONS", None)
        self.env.update({"ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX": self.key.hex(),
                         "RCLONE_CONFIG": str(self.config),
                         "ALPHAFEST_BACKUP_DRIVE_FOLDER_ID": self.folder_id})

    def run_tool(self, *, executar=False, runner=None, remote="alphafestdrive:", snapshot=None):
        with patch.dict(os.environ, self.env, clear=True):
            return preparar_envio_hf259(
                self.package, remote, snapshot or self.snapshot,
                executar=executar, runner=runner, **self.params,
            )

    def test_preflight_offline_sem_transferencia(self):
        result = self.run_tool()
        self.assertTrue(result["preflight_aprovado"])
        self.assertFalse(result["envio_executado"])
        self.assertFalse(result["restauracao_comprovada"])

    def test_enviar_so_lista_fechada_e_conferir_download(self):
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            if args[1] == "lsf":
                return type("Proc", (), {"returncode": 0, "stdout": ""})()
            if args[1] == "copy":
                self.assertEqual(sorted(kwargs["input"].splitlines()),
                                 ["bucket.age", "manifesto.hmac", "manifesto.json", "postgres.age"])
            return type("Proc", (), {"returncode": 0})()
        result = self.run_tool(executar=True, runner=runner)
        self.assertTrue(result["integridade_remota_comprovada"])
        self.assertEqual([args[1] for args in calls], ["lsf", "copy", "check"])
        self.assertIn("--immutable", calls[1])
        self.assertIn("--files-from", calls[1])
        self.assertIn("--download", calls[2])
        self.assertEqual(calls[1][3], "alphafestdrive:" + self.snapshot)
        self.assertFalse(any(op in args for args in calls
                             for op in ("delete", "sync", "move", "purge")))

    def test_falha_de_upload_nao_exclui_origens(self):
        calls = []
        def failed(args, **_kwargs):
            calls.append(args)
            return type("Proc", (), {"returncode": 0 if args[1] == "lsf" else 3, "stdout": ""})()
        with self.assertRaisesRegex(ValueError, "falha_no_envio"):
            self.run_tool(executar=True, runner=failed)
        self.assertEqual([x[1] for x in calls], ["lsf", "copy"])
        self.assertTrue((self.package / "postgres.age").exists())

    def test_hmac_incorreto_impede_transferencia(self):
        (self.package / "manifesto.hmac").write_text("0" * 64 + "\n")
        with self.assertRaisesRegex(ValueError, "integridade_ou_autenticacao_reprovadas"):
            self.run_tool(executar=True, runner=lambda *_a, **_kw: self.fail("network invoked"))

    def test_sql_extra_e_symlink_impedem_preflight(self):
        p = self.package / "dados.sql"
        p.write_text("simulacao", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "integridade_ou_autenticacao_reprovadas"):
            self.run_tool()
        p.unlink()
        (self.package / "adicional.age").symlink_to(self.package / "postgres.age")
        with self.assertRaisesRegex(ValueError, "integridade_ou_autenticacao_reprovadas"):
            self.run_tool()

    def test_execucao_em_ci_bloqueada(self):
        with patch.dict(os.environ, dict(self.env, CI="true"), clear=True):
            with self.assertRaisesRegex(ValueError, "execucao_em_ci_bloqueada"):
                preparar_envio_hf259(self.package, "alphafestdrive:", self.snapshot,
                                     executar=True, runner=lambda *_a, **_kw: self.fail("upload"), **self.params)

    def test_config_dentro_git_e_arquivo_publico_rejeitados(self):
        repo = self.root / "repo"
        repo.mkdir(mode=0o700)
        (repo / ".git").mkdir()
        conf = repo / "rclone.conf"
        conf.write_text("[ficticio]\ntype=drive\n")
        conf.chmod(0o600)
        with patch.dict(os.environ, dict(self.env, RCLONE_CONFIG=str(conf)), clear=True):
            with self.assertRaisesRegex(ValueError, "credencial_rclone_insegura"):
                preparar_envio_hf259(self.package, "alphafestdrive:", self.snapshot,
                                     executar=True, runner=lambda *_a, **_kw: self.fail("upload"), **self.params)
        (self.package / "postgres.age").chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_cifrado_inseguro"):
            self.run_tool()

    def test_hf260_pasta_errada_bloqueia_antes_da_rede(self):
        env = dict(self.env, ALPHAFEST_BACKUP_DRIVE_FOLDER_ID="outraPastaFicticia2026XYZ")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "pasta_google_drive_nao_corresponde"):
                preparar_envio_hf259(self.package, "alphafestdrive:", self.snapshot,
                                     executar=True, runner=lambda *_a, **_kw: self.fail("upload"), **self.params)

    def test_hf260_sem_id_de_pasta_bloqueia(self):
        env = dict(self.env)
        env.pop("ALPHAFEST_BACKUP_DRIVE_FOLDER_ID")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "id_da_pasta_esperada_invalido"):
                preparar_envio_hf259(self.package, "alphafestdrive:", self.snapshot,
                                     executar=True, runner=lambda *_a, **_kw: self.fail("upload"), **self.params)

    def test_hf260_remote_nao_drive_ou_sem_cliente_oauth(self):
        self.config.write_text(
            "[alphafestdrive]\ntype = local\nroot_folder_id = " + self.folder_id +
            "\nclient_id = pessoal\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "remote_nao_e_google_drive"):
            self.run_tool(executar=True, runner=lambda *_a, **_kw: self.fail("upload"))
        self.config.write_text(
            "[alphafestdrive]\ntype = drive\nroot_folder_id = " + self.folder_id +
            "\n", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "cliente_oauth_proprio_nao_configurado"):
            self.run_tool(executar=True, runner=lambda *_a, **_kw: self.fail("upload"))

    def test_hf260_override_ambiental_rejeitado(self):
        env = dict(self.env, RCLONE_CONFIG_ALPHAFESTDRIVE_ROOT_FOLDER_ID="redirecionamento")
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(ValueError, "substituicao_ambiental_do_remote_bloqueada"):
                preparar_envio_hf259(self.package, "alphafestdrive:", self.snapshot,
                                     executar=True, runner=lambda *_a, **_kw: self.fail("upload"), **self.params)

    def test_remote_e_snapshot_malformados(self):
        for remote in ("alphafestdrive:../../", "../../escape", "x:\\fake"):
            with self.assertRaisesRegex(ValueError, "destino_ou_snapshot_invalido"):
                self.run_tool(remote=remote)
        with self.assertRaisesRegex(ValueError, "destino_ou_snapshot_invalido"):
            self.run_tool(snapshot="../invalido")

    def test_snapshot_ja_existente_rejeitado(self):
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            return type("Proc", (), {
                "returncode": 0, "stdout": self.snapshot + "/\n",
            })()
        with self.assertRaisesRegex(ValueError, "snapshot_remoto_ja_existente"):
            self.run_tool(executar=True, runner=runner)
        self.assertEqual([x[1] for x in calls], ["lsf"])

    def test_listagem_remota_falhou_rejeitar(self):
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            return type("Proc", (), {"returncode": 1, "stdout": ""})()
        with self.assertRaisesRegex(ValueError, "destino_remoto_nao_verificavel"):
            self.run_tool(executar=True, runner=runner)
        self.assertEqual([x[1] for x in calls], ["lsf"])

    def test_falha_verificacao_remota_nao_e_aprovada(self):
        calls = []
        def runner(args, **_kwargs):
            calls.append(args)
            return type("Proc", (), {"returncode": 2 if args[1] == "check" else 0, "stdout": ""})()
        with self.assertRaisesRegex(ValueError, "falha_no_envio"):
            self.run_tool(executar=True, runner=runner)
        self.assertEqual([x[1] for x in calls], ["lsf", "copy", "check"])

    def test_pacote_alterado_durante_transferencia_bloqueia_status(self):
        calls = []
        def runner(args, **_kwargs):
            calls.append(args)
            if args[1] == "copy":
                p = self.package / "postgres.age"
                p.write_bytes(p.read_bytes() + b"alterado")
            return type("Proc", (), {"returncode": 0, "stdout": ""})()
        with self.assertRaisesRegex(ValueError, "pacote_alterado_durante_envio"):
            self.run_tool(executar=True, runner=runner)
        self.assertEqual([x[1] for x in calls], ["lsf", "copy"])


if __name__ == "__main__":
    unittest.main()
