"""HF89: testes estaticos de controles de seguranca sem conexao com producao."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
BACKUP = ROOT / ".github/workflows/hf86-backup-cifrado.yml"
RELEASE = ROOT / ".github/workflows/sincronizar-rodape-manager.yml"
# Consolidacao do CI: a auditoria HF87 passou a rodar no workflow consolidado.
AUDIT = ROOT / ".github/workflows/ci-seguranca-backup.yml"


class GuardrailsHF89(unittest.TestCase):
    def test_backup_exige_privacidade_main_e_protecao(self):
        workflow = BACKUP.read_text(encoding="utf-8")
        self.assertIn("github.event.repository.private == true", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.ref_protected == true", workflow)
        self.assertIn("permissions:\n  contents: read", workflow)
        self.assertNotIn("pull_request_target:", workflow)

    def test_release_atual_depende_de_push_direto_na_main(self):
        """Alerta de compatibilidade: nao proteger main sem revisar esta rotina."""
        workflow = RELEASE.read_text(encoding="utf-8")
        self.assertIn("push:\n    branches: [main]", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("git push", workflow)
        self.assertIn("VERSAO VERSAO.txt RELEASE_INFO.json", workflow)

    def test_release_usa_pr_quando_main_protegida(self):
        workflow = RELEASE.read_text(encoding="utf-8")
        self.assertIn("if: github.event_name == 'push' && !github.ref_protected", workflow)
        self.assertIn("if: github.event_name == 'push' && github.ref_protected", workflow)
        self.assertIn("gh pr create --base main", workflow)
        self.assertIn("permissions:\n  contents: read\njobs:\n  validar:", workflow)
        self.assertIn("    needs: validar", workflow)
        self.assertIn("      pull-requests: write", workflow)
        self.assertIn('git push origin "$branch"', workflow)

    def test_auditoria_preventiva_em_pull_request(self):
        workflow = AUDIT.read_text(encoding="utf-8")
        self.assertIn("pull_request:", workflow)
        self.assertIn("scripts/hf87_repo_security_audit.py", workflow)
        self.assertIn("permissions:\n  contents: read", workflow)


if __name__ == "__main__":
    unittest.main()
