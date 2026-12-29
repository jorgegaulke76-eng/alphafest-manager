"""HF156 — testes com arquivos sintéticos em pasta temporária."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from backup.bundle_cifrado_hf156 import (
    PacoteErro, criar_pacote_local, conferir_pacote_local, chave_de_ambiente
)

CHAVE = bytes(range(32))


class PacoteHF156(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.orig = self.raiz / "origem"
        self.orig.mkdir()
        (self.orig / "db.dump").write_bytes(b"POSTGRES-TESTE")
        (self.orig / "image.bin").write_bytes(b"STORAGE-TESTE")
        self.dest = self.raiz / "copia.afbak"
        self.manifesto = {
            "versao": 1, "arquivos": [
                {"caminho": "db.dump", "tipo": "postgresql",
                 "sha256": hashlib.sha256(b"POSTGRES-TESTE").hexdigest()},
                {"caminho": "image.bin", "tipo": "storage",
                 "sha256": hashlib.sha256(b"STORAGE-TESTE").hexdigest()},
            ],
        }

    def test_empacota_e_autentica_sem_escrever_claro_no_destino(self):
        status = criar_pacote_local(
            self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True
        )
        self.assertTrue(status["cifrado"])
        self.assertFalse(status["restauracao_comprovada"])
        cifrado = self.dest.read_bytes()
        self.assertNotIn(b"POSTGRES-TESTE", cifrado)
        self.assertNotIn(b"STORAGE-TESTE", cifrado)
        self.assertEqual(conferir_pacote_local(self.dest, CHAVE)["itens"], 2)
        self.assertFalse(conferir_pacote_local(self.dest, CHAVE)["restauracao_comprovada"])

    def test_desativado_por_padrao(self):
        with self.assertRaises(PacoteErro):
            criar_pacote_local(self.orig, self.manifesto, CHAVE, self.dest)
        self.assertFalse(self.dest.exists())

    def test_nunca_sobrescreve_destino(self):
        self.dest.write_bytes(b"EXISTENTE")
        with self.assertRaises(PacoteErro):
            criar_pacote_local(
                self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True
            )
        self.assertEqual(self.dest.read_bytes(), b"EXISTENTE")

    def test_destino_dentro_origem_bloqueado(self):
        with self.assertRaises(PacoteErro):
            criar_pacote_local(
                self.orig, self.manifesto, CHAVE, self.orig / "saida.afbak",
                autorizacao_local=True,
            )

    def test_copia_somente_banco_bloqueada(self):
        self.manifesto["arquivos"].pop()
        with self.assertRaises(PacoteErro):
            criar_pacote_local(
                self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True
            )

    def test_alteracao_no_arquivo_bloqueada(self):
        (self.orig / "db.dump").write_bytes(b"ALTERADO")
        with self.assertRaises(PacoteErro):
            criar_pacote_local(
                self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True
            )

    def test_pacote_adulterado_nao_autentica(self):
        criar_pacote_local(self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True)
        b = bytearray(self.dest.read_bytes())
        b[-1] ^= 1
        self.dest.write_bytes(b)
        with self.assertRaises(PacoteErro):
            conferir_pacote_local(self.dest, CHAVE)

    def test_chave_incorreta_nao_autentica(self):
        criar_pacote_local(self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True)
        with self.assertRaises(PacoteErro):
            conferir_pacote_local(self.dest, bytes(reversed(CHAVE)))

    def test_fonte_acima_limite_falha_sem_saida(self):
        # Arquivo esparso: não aloca realmente 32 MiB.
        with (self.orig / "db.dump").open("wb") as f:
            f.truncate(33 * 1024 * 1024)
        self.manifesto["arquivos"][0]["sha256"] = hashlib.sha256(
            (self.orig / "db.dump").read_bytes()
        ).hexdigest()
        with self.assertRaises(PacoteErro):
            criar_pacote_local(
                self.orig, self.manifesto, CHAVE, self.dest, autorizacao_local=True
            )
        self.assertFalse(self.dest.exists())

    def test_sem_chave_nao_habilita(self):
        nome = "ALPHAFEST_HF156_TEST_KEY"
        anterior = os.environ.pop(nome, None)
        try:
            with self.assertRaises(PacoteErro):
                chave_de_ambiente(nome)
        finally:
            if anterior is not None:
                os.environ[nome] = anterior


if __name__ == "__main__":
    unittest.main()
