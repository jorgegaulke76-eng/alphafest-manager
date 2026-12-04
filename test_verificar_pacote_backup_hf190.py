"""HF190: testes locais com bytes ficticios, sem rede nem dados reais."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "verificar_pacote_backup_hf190.py"
spec = importlib.util.spec_from_file_location("verificar_pacote_backup_hf190", SCRIPT)
modulo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(modulo)


class PacoteBackupHF190(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.itens = []
        self._add("db.age", b"encrypted database dummy bytes", "postgres", app_data_rows=45)
        self._add("bucket-a.age", b"encrypted objects A", "storage", bucket="bucket-a", objetos=2)
        self._add("bucket-b.age", b"encrypted objects B", "storage", bucket="bucket-b", objetos=1)
        self._manifesto()

    def _add(self, nome, data, tipo, **extras):
        (self.dir / nome).write_bytes(data)
        self.itens.append({
            "tipo": tipo, "arquivo": nome, "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), **extras,
        })

    def _manifesto(self):
        (self.dir / "manifesto.json").write_text(
            json.dumps({"versao": 1, "arquivos": self.itens}), encoding="utf-8"
        )

    def _check(self, buckets=2, objetos=3, app_rows=45):
        return modulo.verificar_pacote_hf190(
            self.dir, buckets_esperados=buckets, objetos_esperados=objetos,
            app_rows_esperadas=app_rows,
        )

    def test_integridade_local_nao_prova_restauracao(self):
        result = self._check()
        self.assertTrue(result["integros"])
        self.assertTrue(result["escopo_declarado_consistente"])
        self.assertFalse(result["restauracao_comprovada"])
        self.assertEqual(result["buckets_declarados"], 2)

    def test_copia_danificada_e_detectada(self):
        (self.dir / "db.age").write_bytes(b"changed bytes, wrong hash data")
        self.assertFalse(self._check()["integros"])

    def test_buckets_objetos_e_linhas_independentes(self):
        self.assertIn("quantidade_buckets_divergente", self._check(buckets=3)["erros"])
        self.assertIn("quantidade_objetos_divergente", self._check(objetos=543)["erros"])
        self.assertIn("quantidade_app_rows_divergente", self._check(app_rows=50)["erros"])

    def test_nao_aceita_path_traversal_ou_simbolicos(self):
        self.itens[0]["arquivo"] = "../fora.age"
        self._manifesto()
        self.assertIn("caminho_inseguro", self._check()["erros"])
        self.itens[0]["arquivo"] = "db.age"
        self._manifesto()
        (self.dir / "db.age").unlink()
        (self.dir / "db.age").symlink_to(self.dir / "bucket-a.age")
        self.assertIn("artefato_ausente_ou_link", self._check()["erros"])

    def test_faltam_arquivos_ou_metadados(self):
        (self.dir / "bucket-b.age").unlink()
        self.assertIn("artefato_ausente_ou_link", self._check()["erros"])
        (self.dir / "manifesto.json").unlink()
        self.assertEqual(self._check()["erros"], ["manifesto_ausente"])

    def test_duplicado_ou_falta_dump(self):
        self.itens[2]["arquivo"] = "bucket-a.age"
        self._manifesto()
        self.assertIn("arquivo_duplicado", self._check()["erros"])
        self.itens = self.itens[1:]
        self._manifesto()
        self.assertIn("postgres_unico_ausente", self._check()["erros"])

    def test_hf257_rejeita_sql_em_claro_na_pasta_do_backup(self):
        (self.dir / "data.sql").write_bytes(b"conteudo ficticio em claro")
        resultado = self._check()
        self.assertFalse(resultado["integros"])
        self.assertIn("arquivo_extra_ou_tipo_invalido", resultado["erros"])
        self.assertFalse(resultado["restauracao_comprovada"])

    def test_hf257_rejeita_pacote_orfao_e_diretorio_extra(self):
        (self.dir / "nao-inventariado.age").write_bytes(b"objeto ficticio")
        self.assertIn("arquivo_extra_ou_tipo_invalido", self._check()["erros"])
        (self.dir / "nao-inventariado.age").unlink()
        (self.dir / "subpasta").mkdir()
        self.assertIn("arquivo_extra_ou_tipo_invalido", self._check()["erros"])

    def test_hf257_aceita_assinatura_hmac_auxiliar_da_hf191(self):
        (self.dir / "manifesto.hmac").write_text("0" * 64 + "\\n", encoding="ascii")
        resultado = self._check()
        self.assertTrue(resultado["integros"])
        self.assertFalse(resultado["restauracao_comprovada"])

    def test_hf257_recusa_link_extra_sem_seguir(self):
        (self.dir / "chave.pem").symlink_to(self.dir / "db.age")
        resultado = self._check()
        self.assertFalse(resultado["integros"])
        self.assertIn("arquivo_extra_ou_tipo_invalido", resultado["erros"])

    def test_inteiros_invalidos_falham(self):
        with self.assertRaises(ValueError):
            self._check(buckets=True)
        with self.assertRaises(ValueError):
            self._check(objetos=-1)


if __name__ == "__main__":
    unittest.main()
