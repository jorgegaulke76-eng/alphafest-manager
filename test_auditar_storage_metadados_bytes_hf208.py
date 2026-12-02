"""HF208: nenhum acesso remoto, arquivos ficticios em diretorios privados."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

source = Path(__file__).parent / "scripts" / "auditar_storage_metadados_bytes_hf208.py"
spec = importlib.util.spec_from_file_location("hf208", source)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class StorageHF208(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "priv"
        self.root.mkdir(mode=0o700)
        self.files = self.root / "files"
        self.files.mkdir(mode=0o700)
        self.meta = self.root / "meta.json"
        self.manifest = self.root / "manifest.json"
        self.project = "projeto_ficticio"
        self.snap = "a" * 64
        self.key = "a" + "b" * 32
        self.data = b"arquivo inteiramente ficticio"
        self.sha = hashlib.sha256(self.data).hexdigest()
        self.file = self.files / "objeto.bin"
        self.file.write_bytes(self.data)
        self.file.chmod(0o600)
        self.m = {"versao": 1, "projeto": self.project, "snapshot": self.snap,
                  "objetos": [{"id": self.key, "bytes": len(self.data), "sha256": self.sha}]}
        self.b = {"versao": 1, "projeto": self.project, "snapshot": self.snap,
                  "objetos": [{"id": self.key, "bytes": len(self.data),
                                "sha256": self.sha, "arquivo": "objeto.bin"}]}
        self.save()

    def save(self):
        for path, obj in ((self.meta, self.m), (self.manifest, self.b)):
            path.write_text(json.dumps(obj))
            path.chmod(0o600)

    def audit(self):
        return mod.auditar_storage_hf208(
            self.meta, self.manifest, self.files, projeto_esperado=self.project,
            snapshot_esperado=self.snap)

    def test_hash_local_corresponde(self):
        out = self.audit()
        self.assertEqual(out["objetos_iguais"], 1)
        self.assertEqual(out["bytes_lidos_localmente"], len(self.data))
        self.assertEqual(out["ausentes"], 0)
        self.assertEqual(out["divergentes"], 0)
        self.assertFalse(out["metadados_de_origem_validados"])
        self.assertFalse(out["backup_completo"])

    def test_bytes_alterados_sao_detectados(self):
        self.file.write_bytes(b"alterado")
        self.file.chmod(0o600)
        self.assertEqual(self.audit()["divergentes"], 1)

    def test_hash_declarado_diferente(self):
        self.b["objetos"][0]["sha256"] = "c" * 64
        self.save()
        self.assertEqual(self.audit()["divergentes"], 1)

    def test_objeto_ausente(self):
        self.b["objetos"] = []
        self.save()
        out = self.audit()
        self.assertEqual(out["ausentes"], 1)
        self.assertEqual(out["objetos_iguais"], 0)

    def test_objeto_extra(self):
        key2 = "a" + "d" * 32
        self.b["objetos"].append({
            "id": key2, "bytes": len(self.data),
            "sha256": self.sha, "arquivo": "outro.bin"})
        o = self.files / "outro.bin"
        o.write_bytes(self.data)
        o.chmod(0o600)
        self.save()
        self.assertEqual(self.audit()["extras"], 1)

    def test_projeto_divergente(self):
        self.b["projeto"] = "outro_projeto"
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.audit()

    def test_snapshot_divergente(self):
        self.b["snapshot"] = "f" * 64
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.audit()

    def test_inventario_publico(self):
        self.meta.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "inventario_nao_privado"):
            self.audit()

    def test_arquivo_publico(self):
        self.file.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.audit()

    def test_symlink_bloqueado(self):
        self.file.unlink()
        self.file.symlink_to(self.meta)
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.audit()

    def test_caminho_perigoso(self):
        self.b["objetos"][0]["arquivo"] = "../fora.bin"
        self.save()
        with self.assertRaisesRegex(ValueError, "caminho_invalido"):
            self.audit()

    def test_id_duplicado(self):
        self.b["objetos"].append(dict(self.b["objetos"][0]))
        self.save()
        with self.assertRaisesRegex(ValueError, "item_duplicado"):
            self.audit()

    def test_arquivo_reutilizado(self):
        self.b["objetos"].append({"id": "a" + "f" * 32,
                                  "sha256": self.sha, "bytes": len(self.data),
                                  "arquivo": "objeto.bin"})
        self.save()
        with self.assertRaisesRegex(ValueError, "arquivo_reutilizado"):
            self.audit()

    def test_zero_objetos_nao_confirma_backup(self):
        self.m["objetos"] = []
        self.b["objetos"] = []
        self.save()
        res = self.audit()
        self.assertEqual(res["objetos_iguais"], 0)
        self.assertFalse(res["backup_completo"])
        self.assertFalse(res["restauracao_real_comprovada"])

    def test_hash_invalido(self):
        self.m["objetos"][0]["sha256"] = "x" * 64
        self.save()
        with self.assertRaisesRegex(ValueError, "hash_invalido"):
            self.audit()


if __name__ == "__main__":
    unittest.main()
