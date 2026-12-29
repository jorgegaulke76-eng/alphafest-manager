"""HF157: testes offline com bytes ficticios, sem Supabase."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backup.stream_cifrado_hf157 import (
    BLOCK, StreamError, cifrar_arquivo_local, conferir_arquivo_cifrado
)

CHAVE = bytes(range(32))


class StreamingHF157(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.raiz = Path(self.temp.name)
        self.origem = self.raiz / "entrada.bin"
        self.destino = self.raiz / "saida.af157"

    def cifrar(self, data):
        self.origem.write_bytes(data)
        resultado = cifrar_arquivo_local(
            self.origem, self.destino, CHAVE, autorizado=True
        )
        self.assertFalse(resultado["restauracao_comprovada"])
        return conferir_arquivo_cifrado(self.destino, CHAVE)

    def test_multiblocos_e_memoria_limitada(self):
        data = (b"ARQUIVO FICTICIO " * (BLOCK // 17)) * 4
        result = self.cifrar(data)
        self.assertTrue(result["autenticado"])
        self.assertEqual(result["bytes"], len(data))
        self.assertGreater(result["blocos"], 1)
        self.assertFalse(result["restauracao_comprovada"])
        self.assertNotIn(b"ARQUIVO FICTICIO", self.destino.read_bytes())

    def test_arquivo_vazio_tem_final_autenticado(self):
        r = self.cifrar(b"")
        self.assertEqual(r["blocos"], 0)
        self.assertEqual(r["bytes"], 0)

    def test_sem_autorizacao_ou_chave_invalida(self):
        self.origem.write_bytes(b"ficticio")
        with self.assertRaises(StreamError):
            cifrar_arquivo_local(self.origem, self.destino, CHAVE)
        with self.assertRaises(StreamError):
            cifrar_arquivo_local(self.origem, self.destino, b"x", autorizado=True)
        self.assertFalse(self.destino.exists())

    def test_nao_sobrescreve(self):
        self.origem.write_bytes(b"ficticio")
        self.destino.write_bytes(b"existente")
        with self.assertRaises(StreamError):
            cifrar_arquivo_local(self.origem, self.destino, CHAVE, autorizado=True)
        self.assertEqual(self.destino.read_bytes(), b"existente")

    def test_trocar_chave_falha(self):
        self.cifrar(b"ficticio")
        with self.assertRaises(StreamError):
            conferir_arquivo_cifrado(self.destino, bytes(reversed(CHAVE)))

    def test_modificar_bloco_falha(self):
        self.cifrar(b"ficticio")
        blob = bytearray(self.destino.read_bytes())
        blob[35] ^= 0x12
        self.destino.write_bytes(blob)
        with self.assertRaises(StreamError):
            conferir_arquivo_cifrado(self.destino, CHAVE)

    def test_truncamento_de_bloco_falha(self):
        self.cifrar(b"ficticio")
        blob = self.destino.read_bytes()
        self.destino.write_bytes(blob[:-21])
        with self.assertRaises(StreamError):
            conferir_arquivo_cifrado(self.destino, CHAVE)

    def test_truncamento_no_limite_do_bloco_falha(self):
        self.cifrar(b"x" * (BLOCK + 42))
        blob = self.destino.read_bytes()
        # Reter o primeiro bloco completo, mas remover o bloco seguinte e o marcador.
        final_primeiro = len(b"ALPHAFEST-HF157") + 2 + 8 + 4 + BLOCK + 16
        self.destino.write_bytes(blob[:final_primeiro])
        with self.assertRaises(StreamError):
            conferir_arquivo_cifrado(self.destino, CHAVE)

    def test_bytes_extras_apos_final_falham(self):
        self.cifrar(b"ficticio")
        with self.destino.open("ab") as f:
            f.write(b"EXTRA")
        with self.assertRaises(StreamError):
            conferir_arquivo_cifrado(self.destino, CHAVE)

    def test_link_simbolico_na_origem_e_rejeitado(self):
        self.origem.write_bytes(b"ficticio")
        link = self.raiz / "atalho.bin"
        link.symlink_to(self.origem)
        with self.assertRaises(StreamError):
            cifrar_arquivo_local(link, self.destino, CHAVE, autorizado=True)

    def test_erro_de_leitura_limpa_saida_parcial(self):
        self.origem.write_bytes(b"ficticio")
        # Simula erro de leitura local usando interrupcao em writer mais simples:
        with patch("backup.stream_cifrado_hf157.AESGCM.encrypt", side_effect=OSError("falha")):
            with self.assertRaises(StreamError):
                cifrar_arquivo_local(self.origem, self.destino, CHAVE, autorizado=True)
        self.assertFalse(self.destino.exists())


if __name__ == "__main__":
    unittest.main()
