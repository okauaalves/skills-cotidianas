import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import checar as c

class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name)
    def f(self, n, t="x"): p = self.d / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding="utf-8")
    def e(self): self.r = c.checar(self.d); return {i["item"]: i["estado"] for i in self.r["itens"]}
    def test_exemplo_removido_gera_aviso(self):
        x = c.checar(Path(__file__).parents[1] / "exemplos/projeto-ficticio"); i = {k["item"]: k for k in x["itens"]}
        self.assertEqual(i["arquivos_citados"]["estado"], "ausente"); self.assertEqual(i["arquivos_citados"]["evidencias"][0]["linha"], 3)
        self.assertEqual(i["instalacao_documentada"]["estado"], "presente"); self.assertEqual(i["testes_documentados"]["estado"], "ausente")
    def test_completo(self):
        self.f("README.md", "# X\n[l](LICENSE) [w](https://a.b)\n```\npip install x\npytest\n```"); self.f("LICENSE", "MIT License"); self.f("tests/test_a.py"); self.f("examples/a.txt")
        self.assertEqual(set(self.e().values()), {"presente"})
    def test_comando_de_teste_proprio(self): self.f('README.md', '```\npython testar.py\n```'); self.assertEqual(self.e()['testes_documentados'], 'presente')
    def test_vazio(self): self.assertEqual(self.e()["readme"], "ausente"); self.assertEqual(self.e()["licenca"], "ausente")
    def test_chaves_pelo_nome_e_trecho_oculto(self):
        self.f("README.md", "password: abc123"); self.f("app.jks"); self.f(".env"); self.f(".env.example"); self.e()
        self.assertEqual([a["arquivo"] for a in self.r["confira_antes_de_publicar"]], [".env", "app.jks"]); self.assertNotIn("abc123", str(self.r))
    def test_readme_ilegivel(self): (self.d / "README.md").write_bytes(b"\xff\xfe\xfa"); self.assertEqual(self.e()["readme"], "nao_verificado")
if __name__ == "__main__": unittest.main()
