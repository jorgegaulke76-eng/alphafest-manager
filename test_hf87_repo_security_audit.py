"""HF87: valida bloqueio de backups e detector sem exibir credenciais."""
import tempfile
import unittest
from pathlib import Path

from scripts.hf87_repo_security_audit import avaliar

SAFE_WORKFLOW = """name: backup
permissions:
  contents: read
jobs:
  backup:
    if: PRIVATE_GUARD
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
""".replace("PRIVATE_GUARD", "github.event.repository.private == true && github.ref == 'refs/heads/main' && github.ref_protected == true")


class RepoSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        wf = self.root / ".github/workflows/hf86-backup-cifrado.yml"
        wf.parent.mkdir(parents=True)
        wf.write_text(SAFE_WORKFLOW)

    def put(self, name, value):
        p = self.root / name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(value,encoding="utf-8")

    def test_public_repo_never_enables_backup(self):
        result=avaliar(self.root,[],private=False,main_protected=False)
        self.assertTrue(result["backup_bloqueado_com_seguranca"])
        self.assertFalse(result["backup_ativavel"])
        self.assertEqual(result["achados"],[])

    def test_both_prerequisites_required(self):
        for private,protected in [(True,False),(False,True),(False,False)]:
            with self.subTest(private=private,protected=protected):
                r=avaliar(self.root,[],private=private,main_protected=protected)
                self.assertFalse(r["backup_ativavel"])
        self.assertTrue(avaliar(self.root,[],private=True,main_protected=True)["backup_ativavel"])

    def test_token_redacted(self):
        secret="sb_secret_"+"A"*44
        self.put("config.py", f'key = "{secret}"')
        result=avaliar(self.root,["config.py"],private=True,main_protected=True)
        self.assertFalse(result["backup_ativavel"])
        self.assertTrue(any(x["tipo"]=="supabase_secret" for x in result["achados"]))
        self.assertNotIn(secret,str(result))

    def test_sensitive_file_and_path_traversal(self):
        result=avaliar(self.root,[".streamlit/secrets.toml","../outside.py"],private=True,main_protected=True)
        kinds={x["tipo"] for x in result["achados"]}
        self.assertIn("arquivo_sensivel_rastreado",kinds)
        self.assertIn("caminho_invalido",kinds)

    def test_refuses_backup_workflow_without_guards(self):
        self.put(".github/workflows/hf86-backup-cifrado.yml","permissions:\n  contents: write\njobs: {}\n")
        result=avaliar(self.root,[],private=True,main_protected=True)
        kinds={x["tipo"] for x in result["achados"]}
        self.assertIn("bloqueio_backup_incompleto",kinds)
        self.assertIn("permissao_backup_excessiva",kinds)

    def test_safe_example_does_not_find_secret(self):
        self.put("example.py",'NAME = "sb_secret_" + "x" * 44')
        r=avaliar(self.root,["example.py"],private=False,main_protected=False)
        self.assertEqual(r["achados"],[])
        self.assertFalse(r["historico_git_verificado"])


if __name__ == "__main__":
    unittest.main()
