"""HF195: testes sem dados reais nem execucao de comandos externos."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "preflight_backup_hf195.py"
spec = importlib.util.spec_from_file_location("preflight_backup_hf195", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class UsoDisco:
    free = 5 * 1024 * 1024 * 1024


class SemEspaco:
    free = 1


class PreflightBackupHF195(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.trabalho = self.raiz / "trabalho"
        self.destino = self.raiz / "destino"
        self.trabalho.mkdir(mode=0o700)
        self.destino.mkdir(mode=0o700)
        self.env = {
            "ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX": "a" * 64,
            "ALPHAFEST_BACKUP_INVENTORY_HMAC_KEY_HEX": "b" * 64,
        }

    def avaliar(self, **extras):
        return mod.avaliar_preflight_hf195(
            extras.get("trabalho", self.trabalho),
            extras.get("destino", self.destino),
            env=extras.get("env", self.env),
            buscar_comando=extras.get("buscar_comando", lambda nome: "/usr/bin/" + nome),
            disco_livre=extras.get("disco_livre", lambda p: UsoDisco()),
        )

    def test_preflight_local_aprovado_nao_autoriza_backup(self):
        r = self.avaliar()
        self.assertTrue(r["requisitos_locais_ok"])
        self.assertFalse(r["backup_autorizado"])
        self.assertFalse(r["backup_executado"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertIn("restauracao_isolada_nao_comprovada", r["pendencias_operacionais"])

    def test_pasta_publica_bloqueia(self):
        self.trabalho.chmod(0o755)
        r = self.avaliar()
        self.assertFalse(r["requisitos_locais_ok"])
        self.assertIn("trabalho_nao_privado", r["bloqueios_locais"])

    def test_ferramenta_ausente_ou_sem_espaco(self):
        r = self.avaliar(buscar_comando=lambda nome: None,
                         disco_livre=lambda p: SemEspaco())
        self.assertIn("ferramenta_ausente_pg_dump", r["bloqueios_locais"])
        self.assertIn("ferramenta_ausente_pg_restore", r["bloqueios_locais"])
        self.assertIn("ferramenta_ausente_age", r["bloqueios_locais"])
        self.assertIn("espaco_local_insuficiente", r["bloqueios_locais"])

    def test_segredo_nao_vaza_e_chave_invalida_bloqueia(self):
        segredo_falso = "x" * 64
        env = dict(self.env)
        env["ALPHAFEST_BACKUP_MANIFEST_HMAC_KEY_HEX"] = segredo_falso
        r = self.avaliar(env=env)
        self.assertIn("segredo_ausente_ou_invalido_MANIFEST_HMAC_KEY_HEX",
                      r["bloqueios_locais"])
        self.assertNotIn(segredo_falso, str(r))

    def test_rejeita_mesma_pasta_e_aninhamento(self):
        r = self.avaliar(destino=self.trabalho)
        self.assertIn("destino_nao_separado", r["bloqueios_locais"])
        dentro = self.trabalho / "dentro"
        dentro.mkdir(mode=0o700)
        r = self.avaliar(destino=dentro)
        self.assertIn("destino_nao_separado", r["bloqueios_locais"])

    def test_nao_informa_destino_independente_sem_prova(self):
        r = self.avaliar()
        self.assertIn("destino_externo_independente_nao_comprovado",
                      r["pendencias_operacionais"])


if __name__ == "__main__":
    unittest.main()
