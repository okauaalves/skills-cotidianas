import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import revisar as r

class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.d = Path(self.t.name)
    def f(self, t, n="a.txt"): (self.d / n).write_text(t, encoding="utf-8"); return self.d / n
    def cats(self, t): return [a["categoria"] for a in r.analisar([self.f(t)])["achados"]]
    def test_nao_mostra_o_trecho(self):
        x = json.dumps(r.analisar([self.f("fulano@example.com 529.982.247-25 (99) 98888-7777")]))
        for s in ("fulano", "529", "98888"): self.assertNotIn(s, x)
    def test_repetida_conta_cada_uma(self): self.assertEqual(self.cats("a@example.com\nb a@example.com"), ["email"] * 2)
    def test_falsos_positivos(self): self.assertEqual(self.cats("pedido 12345678900, 111.111.111-11, 1.2.3, 2026-12-25, 03/12/2026"), [])
    def test_categorias(self):
        self.assertEqual(self.cats("11.222.333/0001-81"), ["cnpj"]); self.assertEqual(self.cats("4111 1111 1111 1111"), ["cartao"])
        self.assertEqual(self.cats("(99) 98888-7777"), ["telefone"]); self.assertEqual(self.cats("65000-000"), ["cep"])
        self.assertEqual(self.cats('password = "abcdef123"'), ["chave"])
    def test_dispensa_uma_sem_desligar_a_regra(self):
        p = self.f("a@example.com\nb@example.com"); i = r.analisar([p])["achados"][0]["id"]; x = r.analisar([p], None, {i})
        self.assertEqual((len(x["achados"]), x["dispensados"]), (1, 1))
        self.f("c@example.com\nb@example.com"); self.assertEqual(len(r.analisar([p], None, {i})["achados"]), 2)
    def test_ilegivel_nao_vira_limpo(self):
        p = self.d / "x.bin"; p.write_bytes(b"\xff\xfe\x00"); x = r.analisar([p]); self.assertEqual(x["estado"], "incompleto"); self.assertEqual(len(x["nao_analisados"]), 1)
if __name__ == "__main__": unittest.main()
