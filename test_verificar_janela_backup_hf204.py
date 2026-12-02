"""HF204: apenas arquivos ficticios, sem conexoes com producao."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

MOD = Path(__file__).parent / "scripts" / "verificar_janela_backup_hf204.py"
spec = importlib.util.spec_from_file_location("verificar_janela_backup_hf204", MOD)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def hash_bytes(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class JanelaFicticiaHF204(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.raiz = Path(self.t.name)
        self.sql = self.raiz / "sql"
        self.storage = self.raiz / "storage"
        for d in (self.sql, self.storage):
            d.mkdir(mode=0o700)
        for name in mod._SQL:
            p = self.sql / name
            p.write_bytes(b"SQL de teste: " + name.encode("ascii"))
            p.chmod(0o600)
        self.indice = self.storage / "inventario_storage.json"
        self.registro = {"versao": 1, "buckets": ["imagens", "vazio"],
                         "objetos": [
                             {"bucket": "imagens", "nome": "ficticio.png",
                              "arquivo_local": "/nunca/tocar.png",
                              "bytes": 4, "sha256": "f" * 64}
                         ]}
        self.salvar_indice()
        self.projeto = "a" * 20
        self.snapshot = "b" * 64
        self.documento = {
            "versao": 1, "projeto": self.projeto, "snapshot": self.snapshot,
            "eventos": dict(zip(mod._ETAPAS, [
                "2026-12-02T13:00:00Z", "2026-12-02T13:00:10Z",
                "2026-12-02T13:01:00Z", "2026-12-02T13:03:00Z",
                "2026-12-02T13:04:00Z", "2026-12-02T13:08:00Z",
                "2026-12-02T13:09:00Z", "2026-12-02T13:10:00Z"
            ])),
            "sql_sha256": {nome: hash_bytes(self.sql / nome) for nome in mod._SQL},
            "storage": {"inventario_sha256": hash_bytes(self.indice),
                        "buckets": 2, "objetos": 1}
        }
        self.evidencia = self.raiz / "evidencia.json"
        self.salvar()

    def salvar(self):
        self.evidencia.write_text(json.dumps(self.documento), encoding="utf-8")
        self.evidencia.chmod(0o600)

    def salvar_indice(self):
        self.indice.write_text(json.dumps(self.registro), encoding="utf-8")
        self.indice.chmod(0o600)

    def verificar(self):
        return mod.verificar_janela_hf204(
            self.evidencia, self.sql, self.indice,
            projeto_esperado=self.projeto, snapshot_esperado=self.snapshot)

    def test_evidencia_local_valida_sem_prova_de_snapshot(self):
        r = self.verificar()
        self.assertTrue(r["evidencias_locais_conferidas"])
        self.assertEqual(r["arquivos_sql_conferidos"], 3)
        self.assertEqual(r["objetos_declarados"], 1)
        self.assertFalse(r["suspensao_de_escrita_comprovada"])
        self.assertFalse(r["snapshot_transacional_comprovado"])
        self.assertFalse(r["backup_completo"])
        self.assertFalse(r["restauracao_comprovada"])

    def test_ordem_invertida_rejeitada(self):
        self.documento["eventos"]["storage_inicio"] = "2026-12-02T13:02:00Z"
        self.salvar()
        with self.assertRaisesRegex(ValueError, "ordem_eventos_invalida"):
            self.verificar()

    def test_projeto_ou_snapshot_divergente_rejeitado(self):
        self.documento["snapshot"] = "c" * 64
        self.salvar()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.verificar()

    def test_sql_modificado_depois_da_captura_rejeitado(self):
        p = self.sql / "data.sql"
        p.write_bytes(b"CONTEUDO DIVERGENTE")
        p.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "sql_divergente"):
            self.verificar()

    def test_storage_modificado_apos_captura_rejeitado(self):
        self.registro["objetos"].append({"bucket": "vazio", "nome": "novo.bin"})
        self.salvar_indice()
        with self.assertRaisesRegex(ValueError, "inventario_divergente"):
            self.verificar()

    def test_contagem_incorreta_rejeitada(self):
        self.documento["storage"]["objetos"] = 2
        self.salvar()
        with self.assertRaisesRegex(ValueError, "contagens_divergentes"):
            self.verificar()

    def test_objeto_duplicado_rejeitado(self):
        self.registro["objetos"].append(dict(self.registro["objetos"][0]))
        self.salvar_indice()
        self.documento["storage"]["objetos"] = 2
        self.documento["storage"]["inventario_sha256"] = hash_bytes(self.indice)
        self.salvar()
        with self.assertRaisesRegex(ValueError, "objeto_duplicado"):
            self.verificar()

    def test_bucket_com_tipo_invalido_rejeitado_sem_excecao_nao_controlada(self):
        self.registro["buckets"] = [{"nome": "invalido"}]
        self.salvar_indice()
        self.documento["storage"]["buckets"] = 1
        self.documento["storage"]["inventario_sha256"] = hash_bytes(self.indice)
        self.salvar()
        with self.assertRaisesRegex(ValueError, "buckets_invalidos"):
            self.verificar()

    def test_evidencia_aberta_para_terceiros_rejeitada(self):
        self.evidencia.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_nao_privado"):
            self.verificar()

    def test_janela_excede_um_dia_rejeitada(self):
        self.documento["eventos"]["escrita_retomada"] = "2026-12-03T14:00:00Z"
        self.salvar()
        with self.assertRaisesRegex(ValueError, "janela_grande_demais"):
            self.verificar()


if __name__ == "__main__":
    unittest.main()
