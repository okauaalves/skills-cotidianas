import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import backup as b

class SemRestic(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.b = Path(self.t.name).resolve(); self.o = self.b / "dados"; self.o.mkdir(); (self.o / "a.txt").write_text("a" * 2000)
    def test_limite_e_disco_cheio(self):
        self.assertEqual(b.planejar(str(self.o), str(self.b / "r"), 0)["estado"], "bloqueado")
        with mock.patch.object(b.shutil, "disk_usage", return_value=mock.Mock(free=10)):
            self.assertEqual(b.planejar(str(self.o), str(self.b / "r"), 5)["estado"], "bloqueado")
    def test_destino_dentro_da_origem(self):
        with self.assertRaises(b.Erro): b.planejar(str(self.o), str(self.o / "r"), 5)
    def test_sem_senha_definida(self):
        amb = {k: v for k, v in os.environ.items() if not k.startswith("RESTIC")}
        with mock.patch.dict(os.environ, amb, clear=True), mock.patch.object(b.shutil, "which", return_value="restic"):
            with self.assertRaisesRegex(b.Erro, "Não envie a senha"): b.restic(["check"], "r")

@unittest.skipUnless(shutil.which("restic"), "restic não instalado")
class ComRestic(SemRestic):
    def setUp(self):
        super().setUp(); s = self.b / "senha"; s.write_text("senha-de-teste")
        p = mock.patch.dict(os.environ, {"RESTIC_PASSWORD_FILE": str(s), "RESTIC_CACHE_DIR": str(self.b / "cache")}); p.start(); self.addCleanup(p.stop)
        self.r = str(self.b / "repo"); subprocess.run(["restic", "-r", self.r, "init"], check=True, capture_output=True)
        (self.o / "sub").mkdir(); (self.o / "sub/nota [1].txt").write_text("ok")
    def test_restaura_amostra(self):
        rel = b.copiar(str(self.o), self.r, 5, ["a.txt", "sub/nota [1].txt"]); r = b.provar(rel)
        self.assertEqual(r["estado"], "amostra_restaurada", r); self.addCleanup(shutil.rmtree, r["pasta_teste"])
        self.assertNotIn("senha-de-teste", json.dumps([rel, r]))
    def test_mudou_durante_copia(self):
        real = b.restic
        def muda(*a, **k): p = real(*a, **k); (self.o / "a.txt").write_text("outro"); return p
        with mock.patch.object(b, "restic", muda): rel = b.copiar(str(self.o), self.r, 5, ["a.txt"])
        r = b.provar(rel); self.addCleanup(shutil.rmtree, r["pasta_teste"])
        self.assertEqual(r["estado"], "nao_comprovado"); self.assertIn("inconclusivo", r["amostras"][0]["resultado"])
    def test_restauracao_parcial(self):
        rel = b.copiar(str(self.o), self.r, 5, ["a.txt"]); rel["amostras"].append({"arquivo": "sumiu.txt", "sha256": "0", "estavel": True})
        r = b.provar(rel); self.addCleanup(shutil.rmtree, r["pasta_teste"]); self.assertEqual(r["estado"], "nao_comprovado")
if __name__ == "__main__": unittest.main()
