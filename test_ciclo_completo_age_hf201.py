"""HF201: teste de ponta a ponta usando age REAL e dados FICTICIOS.

HF200 -> HF196 -> age decrypt -> inspecao tar sem extrair em disco.
Nao prova restauracao de banco Supabase nem cobre producao.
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


def _importar(nome):
    path = Path(__file__).parent / "scripts" / (nome + ".py")
    spec = importlib.util.spec_from_file_location(nome, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hf200 = _importar("preparar_pacotes_backup_hf200")
hf196 = _importar("empacotar_backup_privado_hf196")
hf190 = _importar("verificar_pacote_backup_hf190")


@unittest.skipUnless(os.name == "posix", "O runner da HF201 requer Linux/POSIX")
class CicloBackupFicticioHF201(unittest.TestCase):
    def test_empacotar_cifrar_decifrar_conferir_bytes(self):
        self.assertIsNotNone(shutil.which("age"), "age real obrigatorio")
        self.assertIsNotNone(shutil.which("age-keygen"), "age-keygen real obrigatorio")
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            sql = raiz / "sql"
            storage = raiz / "storage"
            pacotes = raiz / "pacotes"
            cifrados = raiz / "cifrados"
            for pasta in (sql, storage, pacotes, cifrados):
                pasta.mkdir(mode=0o700)
            partes_sql = {
                "roles.sql": b"CREATE ROLE exemplo;\n",
                "schema.sql": b"CREATE TABLE public.teste(id int);\n",
                "data.sql": b"COPY public.teste FROM stdin;\n1\n\\.\n",
            }
            for nome, dados in partes_sql.items():
                path = sql / nome
                path.write_bytes(dados)
                path.chmod(0o600)
            objeto = storage / "ficticio.bin"
            bytes_objeto = b"imagem-de-teste\x00\x01" * 150
            objeto.write_bytes(bytes_objeto)
            objeto.chmod(0o600)
            indice = storage / "inventario_storage.json"
            indice.write_text(json.dumps({
                "versao": 1, "buckets": ["fotos-teste", "vazio-teste"],
                "objetos": [{
                    "bucket": "fotos-teste",
                    "nome": "clientes/dado-ficticio.bin",
                    "arquivo_local": str(objeto), "bytes": len(bytes_objeto),
                    "sha256": hashlib.sha256(bytes_objeto).hexdigest(),
                }],
            }), encoding="utf-8")
            indice.chmod(0o600)
            previa = hf200.preparar_pacotes_hf200(sql, indice, pacotes, app_rows=1)
            self.assertFalse(previa["pacotes_criados"])
            self.assertFalse(list(pacotes.iterdir()))
            empacotado = hf200.preparar_pacotes_hf200(
                sql, indice, pacotes, app_rows=1, executar=True)
            self.assertEqual(empacotado["pacotes"], 3)
            self.assertFalse(empacotado["backup_completo"])
            especificacao = json.loads(
                (pacotes / "especificacao_hf196.json").read_text(encoding="utf-8"))
            chave = raiz / "chave-temporaria.txt"
            subprocess.run(["age-keygen", "-o", str(chave)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            chave.chmod(0o600)
            recipient = subprocess.check_output(
                ["age-keygen", "-y", str(chave)], text=True,
                stderr=subprocess.DEVNULL).strip()
            simulacao = hf196.empacotar_hf196(especificacao, cifrados, recipient)
            self.assertFalse(simulacao["pacote_criado"])
            cifra = hf196.empacotar_hf196(especificacao, cifrados, recipient, executar=True)
            self.assertEqual(cifra["arquivos_cifrados"], 3)
            self.assertFalse(cifra["restauracao_comprovada"])
            manifesto = json.loads((cifrados / "manifesto.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifesto["arquivos"]), 3)
            buckets_recuperados = []
            for registro in manifesto["arquivos"]:
                criptografado = cifrados / registro["arquivo"]
                bytes_cifrados = criptografado.read_bytes()
                self.assertTrue(bytes_cifrados.startswith(b"age-encryption.org/v1"))
                self.assertEqual(hashlib.sha256(bytes_cifrados).hexdigest(),
                                 registro["sha256"])
                self.assertEqual(len(bytes_cifrados), registro["bytes"])
                decifrado = subprocess.run(
                    ["age", "--decrypt", "-i", str(chave), str(criptografado)],
                    capture_output=True, check=True).stdout
                original_tar = ("postgres.tar" if registro["tipo"] == "postgres"
                                else "bucket-" + registro["arquivo"].split("-")[1].split(".")[0] + ".tar")
                self.assertEqual(decifrado, (pacotes / original_tar).read_bytes())
                with tarfile.open(fileobj=io.BytesIO(decifrado), mode="r:") as tar:
                    self.assertTrue(all(m.isfile() for m in tar.getmembers()))
                    if registro["tipo"] == "postgres":
                        self.assertEqual(set(tar.getnames()), set(partes_sql))
                        for nome, esperado in partes_sql.items():
                            self.assertEqual(tar.extractfile(nome).read(), esperado)
                    else:
                        self.assertIn("indice_privado.json", tar.getnames())
                        meta = json.loads(tar.extractfile("indice_privado.json").read())
                        if meta["bucket"] == "fotos-teste":
                            self.assertEqual(meta["objetos"][0]["nome"],
                                             "clientes/dado-ficticio.bin")
                            self.assertEqual(tar.extractfile("objetos/0.bin").read(),
                                             bytes_objeto)
                        else:
                            self.assertEqual(meta["objetos"], [])
                        buckets_recuperados.append(meta["bucket"])
            self.assertCountEqual(buckets_recuperados, ["fotos-teste", "vazio-teste"])
            checagem = hf190.verificar_pacote_hf190(
                cifrados, buckets_esperados=2, objetos_esperados=1,
                app_rows_esperadas=1)
            self.assertTrue(checagem["integros"])
            self.assertFalse(checagem["restauracao_comprovada"])
            # Alteracao nos bytes cifrados invalida manifesto de hashes.
            arquivo = cifrados / manifesto["arquivos"][0]["arquivo"]
            com_erro = bytearray(arquivo.read_bytes())
            com_erro[-1] ^= 1
            arquivo.write_bytes(com_erro)
            arquivo.chmod(0o600)
            invalido = hf190.verificar_pacote_hf190(
                cifrados, buckets_esperados=2, objetos_esperados=1,
                app_rows_esperadas=1)
            self.assertFalse(invalido["integros"])
            self.assertFalse(invalido["restauracao_comprovada"])


if __name__ == "__main__":
    unittest.main()
