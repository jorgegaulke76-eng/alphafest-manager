"""HF155: testes offline com arquivos temporarios totalmente sinteticos."""
import hashlib
import json
import tempfile
from pathlib import Path
import unittest
from backup.verificador_backup_hf155 import verificar_conjunto_hf155, verificar_manifesto_json_hf155


class VerificadorHF155(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.base = Path(self.dir.name)
        (self.base / "db.dump").write_bytes(b"DB-DE-TESTE")
        (self.base / "objetos").mkdir()
        (self.base / "objetos" / "ficticio.bin").write_bytes(b"STORAGE-DE-TESTE")
        self.manifesto = {
            "versao": 1,
            "arquivos": [
                {"caminho": "db.dump", "tipo": "postgresql",
                 "sha256": hashlib.sha256(b"DB-DE-TESTE").hexdigest()},
                {"caminho": "objetos/ficticio.bin", "tipo": "storage",
                 "sha256": hashlib.sha256(b"STORAGE-DE-TESTE").hexdigest()},
            ],
        }

    def test_duas_categorias_com_hash_valido(self):
        r = verificar_conjunto_hf155(self.base, self.manifesto)
        self.assertTrue(r["valido"])
        self.assertTrue(r["banco_verificado"])
        self.assertTrue(r["storage_verificado"])
        self.assertEqual(r["itens_verificados"], 2)
        self.assertFalse(r["restauracao_comprovada"])

    def test_arquivo_alterado_falha(self):
        (self.base / "db.dump").write_bytes(b"MODIFICADO")
        self.assertFalse(verificar_conjunto_hf155(self.base, self.manifesto)["valido"])

    def test_copia_apenas_banco_nao_e_suficiente(self):
        self.manifesto["arquivos"] = self.manifesto["arquivos"][:1]
        r = verificar_conjunto_hf155(self.base, self.manifesto)
        self.assertFalse(r["valido"])
        self.assertFalse(r["storage_verificado"])

    def test_caminhos_indevidos_e_duplicacao_falham(self):
        for caminho in ("../segredo", "/etc/passwd", "objetos/../db.dump", "a\\b"):
            self.manifesto["arquivos"][0]["caminho"] = caminho
            self.assertFalse(verificar_conjunto_hf155(self.base, self.manifesto)["valido"])
        self.manifesto["arquivos"][0]["caminho"] = "db.dump"
        self.manifesto["arquivos"][1]["caminho"] = "db.dump"
        self.assertFalse(verificar_conjunto_hf155(self.base, self.manifesto)["valido"])

    def test_symlink_nao_e_aceito(self):
        link = self.base / "atalho.bin"
        link.symlink_to(self.base / "db.dump")
        self.manifesto["arquivos"][0]["caminho"] = "atalho.bin"
        self.assertFalse(verificar_conjunto_hf155(self.base, self.manifesto)["valido"])

    def test_manifesto_json_e_invalido(self):
        p = self.base / "manifesto.json"
        p.write_text(json.dumps(self.manifesto), encoding="utf-8")
        self.assertTrue(verificar_manifesto_json_hf155(self.base, p)["valido"])
        p.write_text("{invalido", encoding="utf-8")
        self.assertFalse(verificar_manifesto_json_hf155(self.base, p)["valido"])

    def test_nunca_confirma_restauracao_por_hash(self):
        r = verificar_conjunto_hf155(self.base, self.manifesto)
        self.assertFalse(r["restauracao_comprovada"])
