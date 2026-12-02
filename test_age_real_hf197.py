"""HF197: teste REAL de age com bytes sintéticos, sem rede ou Supabase.

Gera chave descartável no runner, cifra arquivos com o empacotador HF196,
decifra e verifica os bytes. NÃO valida recuperação do serviço AlphaFest.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "empacotar_backup_privado_hf196.py"
spec = importlib.util.spec_from_file_location("empacotar_backup_privado_hf196", SCRIPT)
hf196 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf196)


@unittest.skipUnless(os.name == "posix", "Requer ambiente POSIX")
class AgeRealHF197(unittest.TestCase):
    def test_ferramenta_age_real_obrigatoria(self):
        self.assertIsNotNone(shutil.which("age"), "age deve estar instalado no runner")
        self.assertIsNotNone(shutil.which("age-keygen"), "age-keygen deve estar instalado")

    def test_criptografar_decifrar_e_rejeitar_corrupcao(self):
        if not shutil.which("age") or not shutil.which("age-keygen"):
            self.fail("age e age-keygen obrigatorios; nao substituir por mock")
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            entrada, saida = raiz / "entrada", raiz / "saida"
            entrada.mkdir(mode=0o700)
            saida.mkdir(mode=0o700)
            banco = entrada / "banco.sql"
            objeto = entrada / "objeto.bin"
            dados_banco = b"CREATE TABLE teste(id integer);\nINSERT INTO teste VALUES (1);\n"
            dados_objeto = b"imagem ficticia\x00\x01\x02" * 50
            for p, dados in ((banco, dados_banco), (objeto, dados_objeto)):
                p.write_bytes(dados)
                p.chmod(0o600)
            chave = entrada / "chave-descartavel.txt"
            subprocess.run(["age-keygen", "-o", str(chave)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            chave.chmod(0o600)
            recipient = subprocess.check_output(
                ["age-keygen", "-y", str(chave)], text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            self.assertTrue(recipient.startswith("age1"))
            spec_ficticia = {"versao": 1, "arquivos": [
                {"tipo": "postgres", "id": "banco", "arquivo_local": str(banco),
                 "app_data_rows": 1},
                {"tipo": "storage", "id": "storage", "arquivo_local": str(objeto),
                 "bucket": "ficticio", "objetos": 1},
            ]}
            previa = hf196.empacotar_hf196(spec_ficticia, saida, recipient, executar=False)
            self.assertFalse(previa["pacote_criado"])
            self.assertFalse(list(saida.iterdir()))
            resultado = hf196.empacotar_hf196(spec_ficticia, saida, recipient, executar=True)
            self.assertTrue(resultado["pacote_criado"])
            self.assertFalse(resultado["restauracao_comprovada"])
            manifesto = json.loads((saida / "manifesto.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifesto["arquivos"]), 2)
            for p_original, item in zip((banco, objeto), manifesto["arquivos"]):
                cifrado = saida / item["arquivo"]
                bytes_cifrados = cifrado.read_bytes()
                self.assertTrue(bytes_cifrados.startswith(b"age-encryption.org/v1"))
                self.assertNotEqual(bytes_cifrados, p_original.read_bytes())
                self.assertEqual(hashlib.sha256(bytes_cifrados).hexdigest(), item["sha256"])
                self.assertEqual(cifrado.stat().st_size, item["bytes"])
                dec = subprocess.run(
                    ["age", "--decrypt", "-i", str(chave), str(cifrado)],
                    capture_output=True, check=True,
                )
                self.assertEqual(dec.stdout, p_original.read_bytes())
            # Um destinatario diferente nao consegue decifrar.
            outra = entrada / "outra-chave.txt"
            subprocess.run(["age-keygen", "-o", str(outra)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            outra.chmod(0o600)
            erro_chave = subprocess.run(
                ["age", "--decrypt", "-i", str(outra), str(saida / "banco.age")],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
            )
            self.assertNotEqual(erro_chave.returncode, 0)
            # Corrupcao do arquivo cifrado resulta em falha da autenticação AEAD.
            corrompido = entrada / "corrompido.age"
            alterado = bytearray((saida / "banco.age").read_bytes())
            alterado[-1] ^= 1
            corrompido.write_bytes(alterado)
            corrompido.chmod(0o600)
            erro_integridade = subprocess.run(
                ["age", "--decrypt", "-i", str(chave), str(corrompido)],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False,
            )
            self.assertNotEqual(erro_integridade.returncode, 0)


if __name__ == "__main__":
    unittest.main()
