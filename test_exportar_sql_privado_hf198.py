"""HF198: somente workspace e arquivos fictícios; nenhum dump de produção."""
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "exportar_sql_privado_hf198.py"
spec = importlib.util.spec_from_file_location("exportar_sql_privado_hf198", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ExportarSQLPrivadoHF198(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = Path(self.tmp.name)
        self.work = self.raiz / "workspace"
        self.out = self.raiz / "saida"
        self.work.mkdir(mode=0o700)
        self.out.mkdir(mode=0o700)
        ref = self.work / "supabase" / ".temp"
        ref.mkdir(parents=True)
        (ref / "project-ref").write_text("a" * 20, encoding="ascii")
        self.projeto = "a" * 20
        self.chamadas = []

    def fake_runner(self, cmd, **kwargs):
        self.chamadas.append((cmd, kwargs))
        self.assertEqual(cmd[:4], ["supabase", "db", "dump", "--linked"])
        self.assertEqual(kwargs["cwd"], str(self.work))
        arquivo = Path(cmd[cmd.index("-f") + 1])
        arquivo.write_bytes(b"SQL sintetico")
        arquivo.chmod(0o600)
        return SimpleNamespace(returncode=0)

    def run_export(self, **kw):
        return mod.exportar_sql_hf198(
            self.work, self.out, projeto_esperado=kw.get("projeto", self.projeto),
            executar=kw.get("executar", False),
            runner=kw.get("runner", self.fake_runner),
        )

    def test_dry_run_ignora_executor(self):
        r = self.run_export()
        self.assertTrue(r["vinculo_conferido"])
        self.assertFalse(r["exportacao_executada"])
        self.assertFalse(r["backup_completo"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertFalse(self.chamadas)
        self.assertFalse(list(self.out.iterdir()))

    def test_tres_dumps_sql_sinteticos_somente(self):
        r = self.run_export(executar=True)
        self.assertTrue(r["exportacao_executada"])
        self.assertFalse(r["backup_completo"])
        self.assertEqual(len(self.chamadas), 3)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()),
                         ["data.sql", "roles.sql", "schema.sql"])
        comandos = [c[0] for c in self.chamadas]
        self.assertIn("--role-only", comandos[0])
        self.assertIn("--data-only", comandos[2])
        self.assertIn("--use-copy", comandos[2])
        self.assertNotIn("--db-url", str(comandos))
        self.assertNotIn(self.projeto, str(comandos))

    def test_recusa_projeto_diferente(self):
        with self.assertRaisesRegex(ValueError, "projeto_incorreto"):
            self.run_export(projeto="b" * 20)
        self.assertFalse(list(self.out.iterdir()))

    def test_recusa_destino_ocupado_e_pasta_publica(self):
        (self.out / "existente.txt").write_text("preservar")
        with self.assertRaisesRegex(ValueError, "destino_ocupado"):
            self.run_export(executar=True)
        self.assertEqual((self.out / "existente.txt").read_text(), "preservar")
        (self.out / "existente.txt").unlink()
        self.out.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "diretorio_nao_privado"):
            self.run_export(executar=True)

    def test_falha_no_segundo_dump_limpa_saidas(self):
        def falhar(cmd, **kw):
            if len(self.chamadas) == 1:
                self.chamadas.append((cmd, kw))
                return SimpleNamespace(returncode=1)
            return self.fake_runner(cmd, **kw)
        with self.assertRaisesRegex(ValueError, "falha_dump"):
            self.run_export(executar=True, runner=falhar)
        self.assertFalse(list(self.out.iterdir()))

    def test_hf253_destino_dentro_do_workspace_bloqueado(self):
        interno = self.work / "sql"
        interno.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "destino_sobrepoe_workspace"):
            mod.exportar_sql_hf198(
                self.work, interno, projeto_esperado=self.projeto,
                executar=True, runner=self.fake_runner,
            )
        self.assertFalse(list(interno.iterdir()))
        self.assertFalse(self.chamadas)

    def test_hf253_destino_pai_do_workspace_bloqueado(self):
        # Criar workspace isolado sob um diretório pai 0700 vazio
        parent = self.raiz / "novo-pai"
        parent.mkdir(mode=0o700)
        work = parent / "workspace"
        work.mkdir(mode=0o700)
        ref = work / "supabase" / ".temp"
        ref.mkdir(parents=True)
        (ref / "project-ref").write_text(self.projeto, encoding="ascii")
        with self.assertRaisesRegex(ValueError, "destino_sobrepoe_workspace"):
            mod.exportar_sql_hf198(
                work, parent, projeto_esperado=self.projeto, executar=False,
            )

    def test_hf253_recusa_arvore_git_mesmo_diretorio_privado(self):
        repositorio = self.raiz / "repositorio"
        repositorio.mkdir(mode=0o700)
        (repositorio / ".git").mkdir(mode=0o700)
        destino = repositorio / "artefatos"
        destino.mkdir(mode=0o700)
        with self.assertRaisesRegex(ValueError, "destino_em_repositorio_git"):
            mod.exportar_sql_hf198(
                self.work, destino, projeto_esperado=self.projeto,
                executar=True, runner=self.fake_runner,
            )
        self.assertFalse(list(destino.iterdir()))
        self.assertFalse(self.chamadas)

    def test_hf253_destino_privado_externo_permitido(self):
        resultado = self.run_export(executar=False)
        self.assertFalse(resultado["exportacao_executada"])
        self.assertTrue(resultado["vinculo_conferido"])

    def test_ref_simbolico_nao_aceito(self):
        vinculo = self.work / "supabase" / ".temp" / "project-ref"
        outro = self.work / "real-ref"
        outro.write_text(self.projeto, encoding="ascii")
        vinculo.unlink()
        vinculo.symlink_to(outro)
        with self.assertRaisesRegex(ValueError, "vinculo_ausente"):
            self.run_export()


if __name__ == "__main__":
    unittest.main()
