"""HF213: consolidacao offline somente com relatorios ficticios."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

p = Path(__file__).parent / "scripts" / "consolidar_relatorio_recuperacao_hf213.py"
spec = importlib.util.spec_from_file_location("hf213", p)
hf213 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf213)

FIXTURES = {
    "hf206": {"inventarios_comparados": True, "lacunas": 1,
              "dominios_sem_escopo": 2, "backup_completo": False},
    "hf208": {"inventarios_comparados": True, "ausentes": 0, "extras": 0,
              "divergentes": 1, "objetos_esperados": 3, "backup_completo": False},
    "hf209": {"comparacao_executada": True,
              "inventarios_declarados_estaveis": False, "backup_completo": False},
    "hf210": {"plano_conferido": True, "pendencias": 3,
              "controles_previstos": 18, "autorizacao_de_restauracao": False},
    "hf211": {"plano_lido": True, "comprovantes_ausentes": 1,
              "comprovantes_divergentes": 0, "comprovantes_extras": 0,
              "pendencias_plano": 3, "restauracao_autorizada": False},
    "hf212": {"assinatura_criptografica_valida": True,
              "chave_publica_confere_hash_fora_de_banda": True,
              "declaracao_vinculada_ao_manifesto": True,
              "projeto_snapshot_emissor_conferidos": True,
              "backup_completo": False},
}


class RelatorioHF213(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "privado"
        self.directory.mkdir(mode=0o700)
        self.docs = {k: dict(v) for k, v in FIXTURES.items()}
        self.save()

    def save(self):
        for k, value in self.docs.items():
            file = self.directory / (k + ".json")
            file.write_text(json.dumps(value), encoding="utf-8")
            file.chmod(0o600)

    def run_report(self, names=None):
        names = list(self.docs) if names is None else names
        return hf213.consolidar_hf213({
            k: self.directory / (k + ".json") for k in names})

    def test_todos_presentes_sem_aprovacao(self):
        result = self.run_report()
        self.assertEqual(result["etapas_ausentes"], [])
        self.assertIn("hf206", result["etapas_com_pendencias_declaradas"])
        self.assertIn("hf209", result["etapas_com_pendencias_declaradas"])
        self.assertFalse(result["prontidao_operacional_aprovada"])
        self.assertFalse(result["restauracao_autorizada"])
        self.assertFalse(result["backup_completo"])

    def test_omissao_nao_conta_como_aprovacao(self):
        result = self.run_report(["hf206", "hf210"])
        self.assertEqual(len(result["etapas_ausentes"]), 4)
        self.assertFalse(result["etapas"]["hf211"]["recebido"])
        self.assertFalse(result["prontidao_operacional_aprovada"])

    def test_nenhuma_etapa_continua_bloqueada(self):
        result = hf213.consolidar_hf213({})
        self.assertEqual(len(result["etapas_ausentes"]), 6)
        self.assertFalse(result["restauracao_comprovada"])

    def test_zeros_declarados_nao_aprovam(self):
        for k in ("lacunas", "dominios_sem_escopo"):
            self.docs["hf206"][k] = 0
        for k in ("ausentes", "extras", "divergentes"):
            self.docs["hf208"][k] = 0
        self.docs["hf209"]["inventarios_declarados_estaveis"] = True
        self.docs["hf210"]["pendencias"] = 0
        for k in ("comprovantes_ausentes", "comprovantes_divergentes",
                  "comprovantes_extras", "pendencias_plano"):
            self.docs["hf211"][k] = 0
        self.save()
        out = self.run_report()
        self.assertEqual(out["etapas_com_pendencias_declaradas"], [])
        self.assertFalse(out["evidencias_de_origem_checadas"])
        self.assertFalse(out["restauracao_autorizada"])

    def test_nao_aceita_afirmacao_perigosa(self):
        self.docs["hf210"]["autorizacao_de_restauracao"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "conclusao_insegura"):
            self.run_report()

    def test_valor_booleano_na_contagem_rejeitado(self):
        self.docs["hf206"]["lacunas"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "hf206_invalido"):
            self.run_report()

    def test_conclusao_212_nao_validada(self):
        self.docs["hf212"]["declaracao_vinculada_ao_manifesto"] = False
        self.save()
        with self.assertRaisesRegex(ValueError, "hf212_invalido"):
            self.run_report()

    def test_arquivo_publico(self):
        (self.directory / "hf206.json").chmod(0o644)
        with self.assertRaisesRegex(ValueError, "entrada_nao_privada"):
            self.run_report()

    def test_diretorio_publico(self):
        self.directory.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "entrada_nao_privada"):
            self.run_report()

    def test_symlink_bloqueado(self):
        p = self.directory / "hf206.json"
        p.unlink()
        p.symlink_to(self.directory / "hf208.json")
        with self.assertRaisesRegex(ValueError, "entrada_nao_privada"):
            self.run_report()

    def test_relatorio_nao_objeto(self):
        p = self.directory / "hf206.json"
        p.write_text("[]")
        p.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "entrada_invalida"):
            self.run_report()

    def test_etapa_desconhecida(self):
        with self.assertRaisesRegex(ValueError, "etapa_invalida"):
            hf213.consolidar_hf213({"hf500": self.directory / "hf206.json"})

    def test_pendencias_210_acima_do_limite(self):
        self.docs["hf210"]["pendencias"] = 19
        self.save()
        with self.assertRaisesRegex(ValueError, "hf210_invalido"):
            self.run_report()


if __name__ == "__main__":
    unittest.main()
