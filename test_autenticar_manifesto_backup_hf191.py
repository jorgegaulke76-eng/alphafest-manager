"""HF191: somente manifesto e bytes ficticios; sem segredos reais ou rede."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "autenticar_manifesto_backup_hf191.py"
import sys
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("autenticar_manifesto_backup_hf191", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AutenticacaoHF191(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.chave = bytes(range(32))
        arquivos = []
        for nome, dados, extras in (
            ("db.age", b"fake encrypted database", {"tipo": "postgres", "app_data_rows": 2}),
            ("a.age", b"fake encrypted bucket", {"tipo": "storage", "bucket": "a", "objetos": 3}),
        ):
            (self.pasta / nome).write_bytes(dados)
            arquivos.append({"arquivo": nome, "bytes": len(dados),
                             "sha256": hashlib.sha256(dados).hexdigest(), **extras})
        (self.pasta / "manifesto.json").write_text(
            json.dumps({"versao": 1, "arquivos": arquivos}), encoding="utf-8"
        )

    def _check(self, chave=None):
        return mod.verificar_backup_autenticado_hf191(
            self.pasta, chave if chave is not None else self.chave,
            buckets=1, objetos=3, app_rows=2,
        )

    def test_sem_assinatura_nao_aceita_autodeclaracao(self):
        r = self._check()
        self.assertFalse(r["integridade_local_autenticada"])
        self.assertFalse(r["manifesto_autenticado"])
        self.assertFalse(r["restauracao_comprovada"])

    def test_assinado_e_integridade_sao_independentes(self):
        self.assertTrue(mod.autenticar_manifesto_hf191(self.pasta, self.chave, assinar=True)["autenticado"])
        r = self._check()
        self.assertTrue(r["manifesto_autenticado"])
        self.assertTrue(r["integridade_local_autenticada"])
        self.assertFalse(r["restauracao_comprovada"])
        (self.pasta / "db.age").write_bytes(b"alterado")
        r = self._check()
        self.assertTrue(r["manifesto_autenticado"])
        self.assertFalse(r["integridade_local_autenticada"])

    def test_alteracao_no_manifesto_invalida_hmac(self):
        mod.autenticar_manifesto_hf191(self.pasta, self.chave, assinar=True)
        (self.pasta / "manifesto.json").write_text('{"versao":1,"arquivos":[]}', encoding="utf-8")
        self.assertFalse(self._check()["manifesto_autenticado"])

    def test_chave_errada_e_reassinatura_recusadas(self):
        mod.autenticar_manifesto_hf191(self.pasta, self.chave, assinar=True)
        self.assertFalse(self._check(b"z" * 32)["manifesto_autenticado"])
        r = mod.autenticar_manifesto_hf191(self.pasta, self.chave, assinar=True)
        self.assertEqual(r["motivo"], "assinatura_ja_existe")

    def test_rejeita_simbolo_e_chave_curta(self):
        with self.assertRaises(ValueError):
            mod.autenticar_manifesto_hf191(self.pasta, b"curta")
        (self.pasta / "manifesto.hmac").symlink_to(self.pasta / "manifesto.json")
        self.assertEqual(self._check()["erros"], ["assinatura_link_inseguro"])

    def test_integridade_declarada_nao_afirma_restauracao(self):
        mod.autenticar_manifesto_hf191(self.pasta, self.chave, assinar=True)
        r = mod.verificar_backup_autenticado_hf191(
            self.pasta, self.chave, buckets=2, objetos=3, app_rows=2,
        )
        self.assertTrue(r["manifesto_autenticado"])
        self.assertFalse(r["integridade_local_autenticada"])
        self.assertFalse(r["restauracao_comprovada"])


if __name__ == "__main__":
    unittest.main()
