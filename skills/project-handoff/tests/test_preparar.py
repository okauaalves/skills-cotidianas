import json, sys, tempfile, unittest
from pathlib import Path
B = Path(__file__).parents[1]; sys.path.insert(0, str(B / "scripts"))
import preparar as p
class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name)
    def f(self, n, t): (self.d / n).write_text(t, encoding="utf-8")
    def c(self, *a, v="1.0.0"): r = p.conferir(self.d, a, v, "publicar"); return r, [x["tipo"] for x in r["pendencias"]]
    def test_referencias(self):
        self.f("README.md", "# Oi\n[a](sumiu.md)\n[b](extra.md)"); self.f("extra.md", "segredo do extra")
        r, t = self.c("README.md"); self.assertEqual(t, ["referencia_inexistente", "referencia_fora_da_selecao"]); self.assertNotIn("segredo do extra", json.dumps(r))
    def test_versao_divergente(self): self.f("package.json", '{"version":"2.1.0"}'); self.assertEqual(self.c("package.json")[1], ["versao_divergente"]); self.assertEqual(self.c("package.json", v="v2.1.0")[1], [])
    def test_nao_reproduz_segredo(self):
        self.f("a.md", "token = abcdef123456\n# C:\\Users\\ana\\x"); r, t = self.c("a.md"); self.assertEqual(t, ["possivel_segredo", "caminho_pessoal"]); self.assertNotIn("abcdef", json.dumps(r)); self.assertNotIn("ana", json.dumps(r))
    def test_fora_da_selecao(self): self.f(".env", "A=1"); r, _ = self.c("../x", ".env", "nada.md"); self.assertEqual((len(r["excluidos"]), r["estado"]), (3, "sem_dados"))
    def test_guia(self):
        g = json.loads((B / "exemplos/guia.json").read_text("utf-8")); self.assertEqual(p.validar(g)["estado"], "valido")
        g["etapas"][0]["instrucao"] = "Abra /home/ana/projeto"; self.assertEqual(p.validar(g)["etapas_com_caminho_pessoal"], ["p1"])
    def test_contrato_igual_ao_revisar_passo(self):
        o = B.parent / "revisar-passo/scripts/guia.py"
        if not o.exists(): self.skipTest("skill instalada sozinha")
        self.assertEqual(o.read_bytes(), (B / "scripts/guia.py").read_bytes())
if __name__ == "__main__": unittest.main()
