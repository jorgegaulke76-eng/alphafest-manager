"""HF202: arquivos grandes ficticios, memoria limitada e regressao."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import tracemalloc
import unittest

MODULO = Path(__file__).parent / "scripts" / "preparar_pacotes_backup_hf200.py"
spec = importlib.util.spec_from_file_location("preparar_pacotes_backup_hf200", MODULO)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class StreamingBackupHF202(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        raiz = Path(self.temp.name)
        self.sql, self.storage, self.out = (raiz / x for x in ("sql", "storage", "out"))
        for p in (self.sql, self.storage, self.out):
            p.mkdir(mode=0o700)
        for name in mod.SQL:
            arquivo = self.sql / name
            arquivo.write_bytes(b"sql-ficticio " + name.encode())
            arquivo.chmod(0o600)
        self.obj = self.storage / "grande.bin"
        bloco = b"x" * (1024 * 1024)
        with self.obj.open("wb") as f:
            for _ in range(24):
                f.write(bloco)
        self.obj.chmod(0o600)
        self.indice = self.storage / "inventario_storage.json"
        self.doc = {
            "versao": 1, "buckets": ["bucket-ficticio"],
            "objetos": [{
                "bucket": "bucket-ficticio", "nome": "testes/grande.bin",
                "arquivo_local": str(self.obj), "bytes": self.obj.stat().st_size,
                "sha256": hashlib.sha256(bloco * 24).hexdigest(),
            }]
        }
        self.salvar()

    def salvar(self):
        self.indice.write_text(json.dumps(self.doc), encoding="utf-8")
        self.indice.chmod(0o600)

    def test_24mb_sem_carregar_objeto_inteiro_na_memoria(self):
        tracemalloc.start()
        try:
            resultado = mod.preparar_pacotes_hf200(
                self.sql, self.indice, self.out, app_rows=1, executar=True)
            _, pico = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertTrue(resultado["pacotes_criados"])
        self.assertLess(pico, 20 * 1024 * 1024,
                        "O fluxo não deve carregar o objeto inteiro na RAM")
        self.assertGreater((self.out / "bucket-1.tar").stat().st_size, 24 * 1024 * 1024)
        self.assertTrue((self.out / "postgres.tar").is_file())

    def test_dry_run_sem_escrever_grandes_arquivos(self):
        r = mod.preparar_pacotes_hf200(self.sql, self.indice, self.out, app_rows=1)
        self.assertTrue(r["entradas_conferidas"])
        self.assertFalse(r["pacotes_criados"])
        self.assertFalse(list(self.out.iterdir()))

    def test_arquivo_alterado_depois_do_inventario_e_bloqueado(self):
        self.obj.write_bytes(b"alterado")
        self.obj.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "objeto_corrompido"):
            mod.preparar_pacotes_hf200(
                self.sql, self.indice, self.out, app_rows=1, executar=True)
        self.assertFalse(list(self.out.iterdir()))

    def test_protecao_permissoes_inalterada(self):
        self.obj.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_origem_nao_privado"):
            mod.preparar_pacotes_hf200(self.sql, self.indice, self.out, app_rows=1)
        self.assertFalse(list(self.out.iterdir()))


if __name__ == "__main__":
    unittest.main()
