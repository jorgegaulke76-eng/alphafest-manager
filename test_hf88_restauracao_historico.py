"""HF88 — testes isolados, sem consultar produção e sem exportar dados reais."""
import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.hf86_backup_externo import criar_envelope, BackupError, REQUIRED_DOCUMENTS
from scripts.hf88_restauracao_isolada import recuperar_para_sqlite_isolado
from scripts.hf88_historico_git import auditar


def dados_ficticios():
    keys = sorted(REQUIRED_DOCUMENTS) + [f"doc_ficticio_{i}" for i in range(27)]
    return [
        {"key": key, "value": {"id": i, "nome": "SOMENTE_TESTE", "info": [i, True]},
         "updated_at": "2026-11-28T17:00:00Z"} for i, key in enumerate(keys)
    ]


def git(root, *args):
    subprocess.run(["git", "-C", str(root), *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class OfflineRestoreHF88(unittest.TestCase):
    def setUp(self):
        self.key = bytes(range(32))

    def test_decriptografia_e_recuperacao_sqlite_em_memoria(self):
        original = dados_ficticios()
        blob = criar_envelope(original, self.key,
                              agora=datetime(2026, 11, 28, tzinfo=timezone.utc))
        out = recuperar_para_sqlite_isolado(blob, self.key)
        self.assertTrue(out["sucesso"])
        self.assertEqual(out["documentos_recuperados"], len(original))
        self.assertFalse(out["producao_alterada"])
        self.assertFalse(out["restauracao_postgresql_testada"])
        self.assertNotIn("SOMENTE_TESTE", str(out))

    def test_chave_incorreta_e_corrompida_falham(self):
        blob = criar_envelope(dados_ficticios(), self.key)
        with self.assertRaises(BackupError):
            recuperar_para_sqlite_isolado(blob, b"z"*32)
        with self.assertRaises(BackupError):
            recuperar_para_sqlite_isolado(blob[:-1] + bytes([blob[-1]^1]), self.key)


class HistoricoGitHF88(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.addCleanup(self.td.cleanup)
        self.root = Path(self.td.name)
        git(self.root, "init")
        git(self.root, "config", "user.email", "ci@example.invalid")
        git(self.root, "config", "user.name", "CI")

    def commit(self, content):
        (self.root / "arquivo.py").write_text(content)
        git(self.root, "add", "arquivo.py")
        git(self.root, "commit", "-m", "Teste de historico")

    def test_encontra_segredo_removido_em_commit_antigo_sem_mostrar_valor(self):
        canary = "sb_" + "secret_" + "A"*32
        self.commit("TOKEN = " + repr(canary))
        self.commit("TOKEN = None")
        result = auditar(self.root)
        self.assertGreater(result["blobs_textuais_analisados"], 1)
        self.assertGreater(result["categorias_de_achado"].get("supabase_secret", 0), 0)
        self.assertNotIn(canary, json.dumps(result))
        self.assertTrue(result["revisao_manual_necessaria"])
        self.assertFalse(result["avaliacao_exaustiva"])

    def test_sem_achados_nao_significa_certificacao(self):
        self.commit("message = 'codigo sem credencial'")
        result = auditar(self.root)
        self.assertEqual(result["categorias_de_achado"], {})
        self.assertFalse(result["avaliacao_exaustiva"])


if __name__ == "__main__":
    unittest.main()
