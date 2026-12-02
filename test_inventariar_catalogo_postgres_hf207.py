"""HF207 — somente catálogo FICTICIO e runner de banco simulado."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).parent / "scripts" / "inventariar_catalogo_postgres_hf207.py"
spec = importlib.util.spec_from_file_location("inventariar_catalogo_postgres_hf207", SOURCE)
hf207 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf207)

REGISTROS = [
    {"tipo": "relacao", "esquema": "public", "nome": "pedidos_teste", "detalhe": "r"},
    {"tipo": "relacao", "esquema": "auth", "nome": "users", "detalhe": "r"},
    {"tipo": "relacao", "esquema": "storage", "nome": "objects", "detalhe": "r"},
    {"tipo": "politica", "esquema": "public", "nome": "owner_teste", "detalhe": "pedidos_teste"},
    {"tipo": "politica", "esquema": "auth", "nome": "policy_teste", "detalhe": "users"},
    {"tipo": "funcao", "esquema": "public", "nome": "auxiliar_teste", "detalhe": "103"},
    {"tipo": "extensao", "esquema": "extensions", "nome": "pgcrypto", "detalhe": "1.3"},
]


class RunnerFicticio:
    def __init__(self, itens=None, *, exit_code=0):
        self.itens = REGISTROS if itens is None else itens
        self.exit_code = exit_code
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        class Response:
            pass
        resp = Response()
        resp.returncode = self.exit_code
        resp.stdout = json.dumps(self.itens).encode()
        return resp


class CatalogoPostgresHF207(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.private = Path(self.t.name) / "privado"
        self.private.mkdir(mode=0o700)
        self.key = self.private / "chave.bin"
        self.key.write_bytes(b"A" * 32)
        self.key.chmod(0o600)
        self.dest = self.private / "catalogo.json"
        self.project = "projeto_ficticio"
        self.snap = "b" * 64

    def executar(self, runner, *, execute=True):
        with patch.dict(os.environ, {"PGHOST": "test-host", "PGUSER": "leitor",
                                     "PGDATABASE": "db_sintetico"}):
            return hf207.coletar_catalogo_hf207(
                self.dest, self.key, projeto=self.project,
                snapshot=self.snap, executar=execute, runner=runner)

    def test_por_padrao_nao_contata_banco_nem_escreve(self):
        runner = RunnerFicticio()
        res = self.executar(runner, execute=False)
        self.assertFalse(res["consulta_executada"])
        self.assertEqual(runner.calls, [])
        self.assertFalse(self.dest.exists())

    def test_catalogo_ficticio_gera_inventario_opaco_compat_hf206(self):
        runner = RunnerFicticio()
        res = self.executar(runner)
        self.assertEqual(res["itens_catalogados"], len(REGISTROS))
        self.assertEqual(res["dominios"]["auth_usuarios"], 1)
        self.assertEqual(res["dominios"]["storage_metadados"], 1)
        self.assertEqual(res["dominios"]["rls_permissoes"], 1)
        self.assertFalse(res["origem_auditada"])
        self.assertFalse(res["backup_completo"])
        doc = json.loads(self.dest.read_text())
        self.assertEqual(doc["projeto"], self.project)
        self.assertEqual(doc["snapshot"], self.snap)
        self.assertEqual(len(doc["itens"]), len(REGISTROS))
        self.assertNotIn("pedidos_teste", json.dumps(doc))
        self.assertNotIn("users", json.dumps(doc))
        self.assertNotIn("test-host", json.dumps(doc))
        self.assertTrue(all(len(i["id"]) == 33 and i["id"].startswith("a")
                            for i in doc["itens"]))
        self.assertEqual(self.dest.stat().st_mode & 0o777, 0o600)
        args, kw = runner.calls[0]
        self.assertEqual(args[0], "psql")
        self.assertIn("default_transaction_read_only=on", kw["env"]["PGOPTIONS"])
        self.assertIsNotNone(kw["stderr"])  # stderr nao exibido

    def test_reexecutar_nao_sobrescreve_inventario(self):
        self.executar(RunnerFicticio())
        with self.assertRaisesRegex(ValueError, "destino_nao_privado_ou_ocupado"):
            self.executar(RunnerFicticio())

    def test_chave_exposta_rejeitada_sem_consulta(self):
        self.key.chmod(0o644)
        runner = RunnerFicticio()
        with self.assertRaisesRegex(ValueError, "chave_nao_privada"):
            self.executar(runner)
        self.assertEqual(runner.calls, [])

    def test_pasta_exposta_rejeitada(self):
        self.private.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "destino_nao_privado_ou_ocupado"):
            self.executar(RunnerFicticio())

    def test_registro_duplicado_rejeitado_sem_saida(self):
        rows = REGISTROS + [dict(REGISTROS[0])]
        with self.assertRaisesRegex(ValueError, "catalogo_duplicado"):
            self.executar(RunnerFicticio(rows))
        self.assertFalse(self.dest.exists())

    def test_tipo_malformado_rejeitado(self):
        rows = [{"tipo": "senha", "esquema": "public", "nome": "foo", "detalhe": "r"}]
        with self.assertRaisesRegex(ValueError, "tipo_invalido"):
            self.executar(RunnerFicticio(rows))
        self.assertFalse(self.dest.exists())

    def test_catalogo_truncado_rejeitado(self):
        rows = [REGISTROS[0]] * (hf207.MAX_CATALOGO + 1)
        with self.assertRaisesRegex(ValueError, "catalogo_invalido_ou_truncado"):
            self.executar(RunnerFicticio(rows))
        self.assertFalse(self.dest.exists())

    def test_falha_de_psql_nao_grava(self):
        with self.assertRaisesRegex(ValueError, "falha_consulta_catalogo"):
            self.executar(RunnerFicticio(exit_code=1))
        self.assertFalse(self.dest.exists())

    def test_sem_conexao_nao_executa(self):
        runner = RunnerFicticio()
        with patch.dict(os.environ, {"PGHOST": "", "PGUSER": "", "PGDATABASE": ""}):
            with self.assertRaisesRegex(ValueError, "conexao_nao_configurada"):
                hf207.coletar_catalogo_hf207(
                    self.dest, self.key, projeto=self.project,
                    snapshot=self.snap, executar=True, runner=runner)
        self.assertEqual(runner.calls, [])

    def test_projeto_ou_snapshot_invalido(self):
        with self.assertRaisesRegex(ValueError, "projeto_invalido"):
            hf207.coletar_catalogo_hf207(
                self.dest, self.key, projeto="../fora", snapshot=self.snap)
        with self.assertRaisesRegex(ValueError, "snapshot_invalido"):
            hf207.coletar_catalogo_hf207(
                self.dest, self.key, projeto=self.project, snapshot="naohex")

    def test_ids_diferentes_com_chaves_privadas_diferentes(self):
        r1 = self.executar(RunnerFicticio())
        self.assertEqual(r1["itens_catalogados"], len(REGISTROS))
        ids1 = {i["id"] for i in json.loads(self.dest.read_text())["itens"]}
        self.dest.unlink()
        self.key.write_bytes(b"B" * 32)
        self.key.chmod(0o600)
        self.executar(RunnerFicticio())
        ids2 = {i["id"] for i in json.loads(self.dest.read_text())["itens"]}
        self.assertFalse(ids1 & ids2)


if __name__ == "__main__":
    unittest.main()
