"""HF205: restauracao real PostgreSQL local de SQLs FICTICIOS de pacotes age.

Gates rigorosos: somente CI + banco e usuario especificos + loopback. Nunca
usa credenciais, exports ou ambiente Supabase de producao.
"""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest


def _modulo(nome):
    p = Path(__file__).parent / "scripts" / (nome + ".py")
    spec = importlib.util.spec_from_file_location(nome, p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


hf200 = _modulo("preparar_pacotes_backup_hf200")
hf196 = _modulo("empacotar_backup_privado_hf196")

_SQL = {
    "roles.sql": b"-- Papel de teste: NAO representa roles reais Supabase\nSELECT 1;\n",
    "schema.sql": (
        b"CREATE SCHEMA hf205_fixture;\n"
        b"CREATE TABLE hf205_fixture.pedidos (id integer PRIMARY KEY, nome text NOT NULL);\n"
    ),
    "data.sql": (
        b"COPY hf205_fixture.pedidos (id, nome) FROM stdin;\n"
        b"1\tPedido ficticio\n2\tOutro ficticio\n\\.\n"
    ),
}
_OBJETO = b"arquivo de teste nao confidencial\x00\x01" * 25
_SQL_NOMES = ("roles.sql", "schema.sql", "data.sql")


def _guardas():
    required = {
        "CI": "true",
        "HF205_SOMENTE_FICTICIO": "1",
        "PGHOST": "127.0.0.1",
        "PGPORT": "5432",
        "PGUSER": "hf205_ci",
        "PGDATABASE": "hf205_ci",
    }
    if any(os.environ.get(k) != v for k, v in required.items()):
        raise RuntimeError("hf205_so_executa_em_ci_local_ficticio")
    if not os.environ.get("PGPASSWORD"):
        raise RuntimeError("hf205_credencial_de_teste_ausente")
    if not all(shutil.which(x) for x in ("age", "age-keygen", "psql")):
        raise RuntimeError("hf205_ferramenta_de_teste_ausente")


def _psql(data):
    """Conecta SOMENTE ao banco sintético local e faz rollback em erro."""
    _guardas()
    resultado = subprocess.run(
        ["psql", "-X", "-q", "-A", "-t", "-h", "127.0.0.1", "-p", "5432",
         "-U", "hf205_ci", "-d", "hf205_ci", "-v", "ON_ERROR_STOP=1"],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        check=False, timeout=20,
    )
    return resultado.returncode, resultado.stdout


def _consulta(texto):
    codigo, stdout = _psql((texto + "\n").encode())
    if codigo:
        raise AssertionError("falha_consulta_postgres_ficticio")
    return stdout.decode().strip()


def _escrever(p, data):
    p.write_bytes(data)
    p.chmod(0o600)


def _conteudo_tar(raw, esperado):
    """Apenas arquivos regulares de nome exato; jamais extrair em disco."""
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
        members = tar.getmembers()
        names = [m.name for m in members]
        if (len(names) != len(set(names)) or set(names) != set(esperado)
                or any(not m.isfile() for m in members)):
            raise ValueError("estrutura_tar_inesperada")
        return {n: tar.extractfile(n).read() for n in names}


@unittest.skipUnless(os.name == "posix", "Runner Linux requerido")
class RecuperacaoSinteticaHF205(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _guardas()

    def test_01_recupera_postgres_e_objetos_de_pacote_age(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            sql, storage, pacote, cifrados = [base / x for x in
                                               ("sql", "storage", "pacote", "cifrados")]
            for pasta in (sql, storage, pacote, cifrados):
                pasta.mkdir(mode=0o700)
            for nome, dados in _SQL.items():
                _escrever(sql / nome, dados)
            blob = storage / "objeto.bin"
            _escrever(blob, _OBJETO)
            inventario = storage / "inventario_storage.json"
            _escrever(inventario, json.dumps({
                "versao": 1, "buckets": ["arquivos-ficticios", "vazio-ficticio"],
                "objetos": [{"bucket": "arquivos-ficticios",
                             "nome": "clientes/teste.bin",
                             "arquivo_local": str(blob), "bytes": len(_OBJETO),
                             "sha256": hashlib.sha256(_OBJETO).hexdigest()}]
            }).encode("utf-8"))

            resultado = hf200.preparar_pacotes_hf200(
                sql, inventario, pacote, app_rows=2, executar=True)
            self.assertEqual(resultado["pacotes"], 3)
            self.assertFalse(resultado["backup_completo"])

            key = base / "chave-temporaria.txt"
            subprocess.run(["age-keygen", "-o", str(key)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            key.chmod(0o600)
            recipient = subprocess.check_output(
                ["age-keygen", "-y", str(key)], text=True,
                stderr=subprocess.DEVNULL).strip()
            especificacao = json.loads(
                (pacote / "especificacao_hf196.json").read_text())
            cifra = hf196.empacotar_hf196(
                especificacao, cifrados, recipient, executar=True)
            self.assertEqual(cifra["arquivos_cifrados"], 3)

            manifesto = json.loads((cifrados / "manifesto.json").read_text())
            sql_recuperados = None
            buckets = {}
            for item in manifesto["arquivos"]:
                nome = item["arquivo"]
                self.assertIn(nome, ("postgres.age", "storage-1.age", "storage-2.age"))
                arquivo = cifrados / nome
                raw_cifrado = arquivo.read_bytes()
                self.assertEqual(hashlib.sha256(raw_cifrado).hexdigest(), item["sha256"])
                self.assertEqual(len(raw_cifrado), item["bytes"])
                proc = subprocess.run(
                    ["age", "--decrypt", "-i", str(key), str(arquivo)],
                    capture_output=True, check=True, timeout=20)
                raw = proc.stdout
                if item["tipo"] == "postgres":
                    sql_recuperados = _conteudo_tar(raw, _SQL_NOMES)
                else:
                    # Sem extrair caminhos no host: lê apenas nomes internos controlados.
                    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
                        nomes = tar.getnames()
                        self.assertEqual(len(nomes), len(set(nomes)))
                        self.assertTrue(all(m.isfile() for m in tar.getmembers()))
                        self.assertIn("indice_privado.json", nomes)
                        meta = json.loads(tar.extractfile("indice_privado.json").read())
                        bucket = meta["bucket"]
                        self.assertNotIn(bucket, buckets)
                        if bucket == "arquivos-ficticios":
                            self.assertEqual(set(nomes), {"indice_privado.json",
                                                          "objetos/0.bin"})
                            self.assertEqual(meta["objetos"][0]["nome"],
                                             "clientes/teste.bin")
                            self.assertEqual(tar.extractfile("objetos/0.bin").read(),
                                             _OBJETO)
                            self.assertEqual(hashlib.sha256(_OBJETO).hexdigest(),
                                             meta["objetos"][0]["sha256"])
                        elif bucket == "vazio-ficticio":
                            self.assertEqual(nomes, ["indice_privado.json"])
                            self.assertEqual(meta["objetos"], [])
                        else:
                            self.fail("bucket_ficticio_inesperado")
                        buckets[bucket] = True
            self.assertEqual(set(buckets), {"arquivos-ficticios", "vazio-ficticio"})
            self.assertIsNotNone(sql_recuperados)
            self.assertEqual(sql_recuperados, _SQL)
            # PostgreSQL REAL do service temporario; dados criados apenas no CI.
            comando = b"BEGIN;\n" + b"\n".join(
                sql_recuperados[n] for n in _SQL_NOMES) + b"\nCOMMIT;\n"
            codigo, _ = _psql(comando)
            self.assertEqual(codigo, 0, "falha_restauracao_sql_ficticia")
            self.assertEqual(
                _consulta("SELECT id || ':' || nome FROM hf205_fixture.pedidos ORDER BY id;"),
                "1:Pedido ficticio\n2:Outro ficticio",
            )
            self.assertEqual(
                _consulta("SELECT count(*) FROM hf205_fixture.pedidos;"), "2")
            # Prova apenas a fixture de CI, nunca dados de aplicativo reais.

    def test_02_erro_sql_reverte_transacao(self):
        script = (b"BEGIN;\nCREATE SCHEMA hf205_rejeitado;\n"
                  b"CREATE TABLE hf205_rejeitado.t(id int);\n"
                  b"INSTRUCAO_INVALIDA;\nCOMMIT;\n")
        codigo, _ = _psql(script)
        self.assertNotEqual(codigo, 0)
        self.assertEqual(_consulta(
            "SELECT count(*) FROM information_schema.schemata "
            "WHERE schema_name='hf205_rejeitado';"), "0")


if __name__ == "__main__":
    unittest.main()
