"""HF209 — testes offline inteiramente sintéticos."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

path = Path(__file__).parent / "scripts" / "auditar_estabilidade_sql_storage_hf209.py"
spec = importlib.util.spec_from_file_location("hf209", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class EstabilidadeHF209(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "privado"
        self.root.mkdir(mode=0o700)
        self.projeto = "projeto_ficticio"
        self.snapshot = "b" * 64
        self.keys = ("sql_antes", "storage_antes", "sql_depois", "storage_depois")
        self.docs = {}
        for i, name in enumerate(self.keys):
            self.docs[name] = {
                "versao": 1, "dominio": "sql" if i % 2 == 0 else "storage",
                "projeto": self.projeto, "snapshot": self.snapshot,
                "coletado_em": "2026-12-01T10:00:%02dZ" % i,
                "objetos": [{"id": "a" + "c" * 32, "bytes": 12, "sha256": "d" * 64}],
            }
        self.save()

    def save(self):
        for key, data in self.docs.items():
            p = self.root / (key + ".json")
            p.write_text(json.dumps(data), encoding="utf-8")
            p.chmod(0o600)

    def check(self):
        return mod.auditar_estabilidade_hf209(
            *(self.root / (name + ".json") for name in self.keys),
            projeto=self.projeto, snapshot=self.snapshot)

    def test_iguais_nao_provam_snapshot(self):
        out = self.check()
        self.assertTrue(out["inventarios_declarados_estaveis"])
        self.assertFalse(out["backup_completo"])
        self.assertFalse(out["snapshot_transacional_comprovado"])
        self.assertFalse(out["escrita_suspensa_comprovada"])
        self.assertFalse(out["restauracao_comprovada"])

    def test_alteracao_sql(self):
        self.docs["sql_depois"]["objetos"][0]["sha256"] = "e" * 64
        self.save()
        out = self.check()
        self.assertEqual(out["sql"]["alterados"], 1)
        self.assertFalse(out["inventarios_declarados_estaveis"])

    def test_alteracao_storage(self):
        self.docs["storage_depois"]["objetos"][0]["bytes"] = 13
        self.save()
        self.assertEqual(self.check()["storage"]["alterados"], 1)

    def test_novo_objeto(self):
        self.docs["storage_depois"]["objetos"].append({
            "id": "a" + "f" * 32, "bytes": 0, "sha256": "0" * 64})
        self.save()
        self.assertEqual(self.check()["storage"]["novos"], 1)

    def test_ausente(self):
        self.docs["sql_depois"]["objetos"] = []
        self.save()
        self.assertEqual(self.check()["sql"]["ausentes"], 1)

    def test_id_duplicado(self):
        self.docs["sql_depois"]["objetos"].append(
            dict(self.docs["sql_depois"]["objetos"][0]))
        self.save()
        with self.assertRaisesRegex(ValueError, "id_duplicado"):
            self.check()

    def test_horarios_invertidos(self):
        self.docs["storage_antes"]["coletado_em"] = "2026-12-01T09:00:00Z"
        self.save()
        with self.assertRaisesRegex(ValueError, "horarios_desordenados"):
            self.check()

    def test_horarios_iguais(self):
        self.docs["sql_depois"]["coletado_em"] = self.docs["storage_antes"]["coletado_em"]
        self.save()
        with self.assertRaisesRegex(ValueError, "horarios_desordenados"):
            self.check()

    def test_janela_maior_que_24h(self):
        self.docs["storage_depois"]["coletado_em"] = "2026-12-03T10:00:00Z"
        self.save()
        with self.assertRaisesRegex(ValueError, "janela_maior_24h"):
            self.check()

    def test_snapshot_divergente(self):
        self.docs["storage_depois"]["snapshot"] = "a" * 64
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.check()

    def test_projeto_divergente(self):
        self.docs["sql_depois"]["projeto"] = "outro_projeto"
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.check()

    def test_arquivo_publico(self):
        (self.root / "sql_antes.json").chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.check()

    def test_symlink(self):
        p = self.root / "sql_antes.json"
        p.unlink()
        p.symlink_to(self.root / "sql_depois.json")
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.check()

    def test_domino_trocado(self):
        self.docs["sql_antes"]["dominio"] = "storage"
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.check()

    def test_bytes_invalidos(self):
        self.docs["sql_antes"]["objetos"][0]["bytes"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "bytes_invalidos"):
            self.check()


if __name__ == "__main__":
    unittest.main()
