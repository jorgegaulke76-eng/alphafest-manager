"""HF86: teste isolado da cópia cifrada (sem rede e sem dados reais)."""
import base64
import json
import unittest
from datetime import datetime, timezone
from unittest.mock import Mock
from cryptography.exceptions import InvalidTag

from scripts.hf86_backup_externo import (
    BackupError, criar_envelope, verificar_envelope, validar_config,
    validar_documentos, carregar_documentos, PROJECT_HOST, REQUIRED_DOCUMENTS, MAGIC,
)


def dados():
    result = [
        {"key": key, "value": {"teste": True, "nome": "DADO_PRIVADO_SIMULADO"}, "updated_at": "2026-11-28T18:00:00Z"}
        for key in sorted(REQUIRED_DOCUMENTS)
    ]
    result += [
        {"key": "doc_" + str(n), "value": {"teste": n}, "updated_at": "2026-11-28T18:00:00Z"}
        for n in range(27)
    ]
    return result


class TestHF86(unittest.TestCase):
    def setUp(self):
        self.key = bytes(range(32))
        self.now = datetime(2026,11,28,18,0,tzinfo=timezone.utc)

    def test_copia_aes_gcm_recuperavel_sem_expor_documentos(self):
        blob = criar_envelope(dados(), self.key, agora=self.now)
        self.assertTrue(blob.startswith(MAGIC))
        self.assertNotIn(b"DADO_PRIVADO_SIMULADO", blob)
        result = verificar_envelope(blob, self.key)
        self.assertTrue(result["verificado"])
        self.assertEqual(result["documentos"],len(dados()))
        self.assertFalse(result["restauracao_em_banco_testada"])
        self.assertNotIn("DADO_PRIVADO_SIMULADO",str(result))

    def test_erro_chave_ou_arquivo_modificado(self):
        blob = criar_envelope(dados(), self.key, agora=self.now)
        with self.assertRaises(BackupError):
            verificar_envelope(blob, b"z"*32)
        with self.assertRaises(BackupError):
            verificar_envelope(blob[:-1]+bytes([blob[-1]^1]), self.key)

    def test_snapshot_incompleto_e_bloqueado(self):
        with self.assertRaises(BackupError):
            validar_documentos(dados()[:5])

    def test_ignora_backups_anteriores_sem_recursao(self):
        rows = dados()+[{"key":"backup_20260801","value":{"documentos":"NAO_EXPORTAR"},"updated_at":"2026-11-28"}]
        doc = validar_documentos(rows)
        self.assertEqual(len(doc),len(dados()))
        self.assertNotIn("backup_20260801",[d["key"] for d in doc])

    def test_apenas_host_supabase_esperado(self):
        key="s"*40
        aes=base64.b64encode(self.key).decode()
        url,_,_=validar_config("https://"+PROJECT_HOST,key,aes)
        self.assertEqual(url,"https://"+PROJECT_HOST)
        for target in ["http://"+PROJECT_HOST,"https://attacker.example","https://"+PROJECT_HOST+".bad.com","https://"+PROJECT_HOST+":444"]:
            with self.assertRaises(BackupError):
                validar_config(target,key,aes)

    def test_nao_vaza_valores_em_validacao(self):
        with self.assertRaises(BackupError) as cm:
            validar_documentos([{"key":"clientes_db","value":{"cpf":"DADO_PRIVADO_SIMULADO"}}])
        self.assertNotIn("DADO_PRIVADO_SIMULADO",str(cm.exception))


if __name__ == "__main__":
    unittest.main()
