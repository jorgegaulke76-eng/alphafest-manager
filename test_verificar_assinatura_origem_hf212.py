"""HF212: chaves Ed25519 e manifestos FICTICIOS gerados somente no CI."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

src = Path(__file__).parent / "scripts" / "verificar_assinatura_origem_hf212.py"
spec = importlib.util.spec_from_file_location("hf212", src)
hf212 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hf212)


@unittest.skipUnless(shutil.which("openssl"), "openssl requerido")
class AssinaturaHF212(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / "priv"
        self.dir.mkdir(mode=0o700)
        self.key = self.dir / "chave_teste.pem"
        self.pub = self.dir / "publica.pem"
        self.sig = self.dir / "assinatura.bin"
        self.decl = self.dir / "declaracao.json"
        self.manifest = self.dir / "manifesto.json"
        self.projeto = "alpha_ficticio"
        self.snapshot = "a" * 64
        self.emissor = "executor_privado_ficticio"
        subprocess.run(["openssl", "genpkey", "-algorithm", "ed25519",
                        "-out", str(self.key)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["openssl", "pkey", "-in", str(self.key), "-pubout",
                        "-out", str(self.pub)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.manifest.write_text(json.dumps({
            "versao": 1, "projeto": self.projeto, "snapshot": self.snapshot,
            "arquivos": []}, sort_keys=True), encoding="utf-8")
        self.manifest.chmod(0o600)
        self.sign_manifest()

    def sign_manifest(self):
        data = {"versao": 1, "projeto": self.projeto, "snapshot": self.snapshot,
                "emissor": self.emissor,
                "manifesto_sha256": hashlib.sha256(self.manifest.read_bytes()).hexdigest()}
        self.decl.write_bytes(json.dumps(data, sort_keys=True).encode("utf-8"))
        self.decl.chmod(0o600)
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(self.key),
                        "-rawin", "-in", str(self.decl), "-out", str(self.sig)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for p in (self.key, self.pub, self.sig):
            p.chmod(0o600)

    def verify(self, **changes):
        args = dict(projeto=self.projeto, snapshot=self.snapshot,
                    emissor=self.emissor,
                    chave_sha256=hashlib.sha256(self.pub.read_bytes()).hexdigest())
        args.update(changes)
        return hf212.verificar_origem_hf212(
            self.decl, self.sig, self.pub, self.manifest, **args)

    def test_assinatura_valida_nao_assegura_backup(self):
        result = self.verify()
        self.assertTrue(result["assinatura_criptografica_valida"])
        self.assertTrue(result["declaracao_vinculada_ao_manifesto"])
        self.assertFalse(result["identidade_real_emissor_comprovada"])
        self.assertFalse(result["backup_completo"])
        self.assertFalse(result["restauracao_autorizada"])

    def test_manifesto_alterado_invalida(self):
        self.manifest.write_bytes(self.manifest.read_bytes() + b" ")
        self.manifest.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "manifesto_divergente"):
            self.verify()

    def test_projeto_divergente(self):
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.verify(projeto="outro_projeto")

    def test_snapshot_divergente(self):
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.verify(snapshot="f" * 64)

    def test_emissor_divergente(self):
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.verify(emissor="outro_emissor")

    def test_chave_nao_pinada(self):
        with self.assertRaisesRegex(ValueError, "chave_nao_confiavel"):
            self.verify(chave_sha256="0" * 64)

    def test_declaracao_adulterada_sem_resign(self):
        self.decl.write_bytes(self.decl.read_bytes() + b" ")
        self.decl.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "assinatura_nao_confere"):
            self.verify()

    def test_assinatura_alterada(self):
        data = bytearray(self.sig.read_bytes())
        data[0] ^= 1
        self.sig.write_bytes(data)
        self.sig.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "assinatura_nao_confere"):
            self.verify()

    def test_publica_exposta(self):
        self.pub.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_ou_diretorio_nao_privado"):
            self.verify()

    def test_symlink_assinatura_rejeitado(self):
        self.sig.unlink()
        self.sig.symlink_to(self.pub)
        with self.assertRaisesRegex(ValueError, "arquivo_ou_diretorio_nao_privado"):
            self.verify()

    def test_assinatura_truncada(self):
        self.sig.write_bytes(self.sig.read_bytes()[:32])
        self.sig.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "assinatura_invalida"):
            self.verify()

    def test_manifesto_de_outro_snapshot_rejeitado(self):
        self.manifest.write_text(json.dumps({
            "versao": 1, "projeto": self.projeto,
            "snapshot": "f" * 64, "arquivos": []}), encoding="utf-8")
        self.manifest.chmod(0o600)
        self.sign_manifest()
        with self.assertRaisesRegex(ValueError, "manifesto_identidade_divergente"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
