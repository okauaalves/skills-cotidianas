import json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import organizar as o

class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        b = Path(self.t.name); self.d = b / "dl"; self.d.mkdir(); self.dia = b / "diario.json"
        self.r = b / "r.json"
        self.r.write_text(json.dumps({"v": 1, "projetos": [{"nome": "Aurora", "contem": ["aurora"]}, {"nome": "Sol", "contem": ["sol"]}]}))
    def f(self, n, c="x"): (self.d / n).write_text(c); return self.d / n
    def plano(self): return o.planejar(self.d, self.r)
    def test_plano_agrupa_e_nao_altera(self):
        self.f("pedido-4821 2026-12-03.pdf"); self.f("PEDIDO_4821_03-12-2026.xml"); self.f("aurora logo.png")
        self.f("video.crdownload"); self.f("ferias.jpg"); self.f("aurora sol.txt")
        if os.name != "nt": (self.d / "atalho").symlink_to(self.d / "ferias.jpg")
        antes = sorted(os.listdir(self.d)); p = self.plano()
        self.assertEqual(antes, sorted(os.listdir(self.d)))
        g = {x["destino"]: x for x in p["grupos"]}
        self.assertEqual(len(g["Pedido 4821 2026-12-03"]["itens"]), 2)
        self.assertEqual(g["Pedido 4821 2026-12-03"]["situacao"], "confirmar")
        self.assertEqual(g["Aurora"]["situacao"], "pronto")
        self.assertEqual(g[None]["opcoes"], ["Aurora", "Sol"])
        self.assertEqual(p["sem_regra"], ["ferias.jpg"])
        self.assertIn("download incompleto", [i["motivo"] for i in p["ignorados"]])
    def test_homonimas_nao_sobrescreve(self):
        self.f("nota aurora.pdf", "nova"); (self.d / "Aurora").mkdir(); (self.d / "Aurora/nota aurora.pdf").write_text("antiga")
        p = self.plano(); self.assertTrue(p["grupos"][0]["itens"][0]["colisao"])
        r = o.aplicar(p, ["g1"], self.dia); self.assertEqual(r["pulados"][0]["motivo"], "já existe no destino")
        self.assertEqual((self.d / "Aurora/nota aurora.pdf").read_text(), "antiga"); self.assertEqual((self.d / "nota aurora.pdf").read_text(), "nova")
    def test_so_aprovados_e_desfazer(self):
        self.f("aurora a.txt"); self.f("sol b.txt"); p = self.plano()
        ida = next(g["id"] for g in p["grupos"] if g["destino"] == "Aurora"); o.aplicar(p, [ida], self.dia)
        self.assertTrue((self.d / "sol b.txt").exists()); self.assertFalse((self.d / "aurora a.txt").exists())
        self.assertEqual(o.desfazer(self.dia)["devolvidos"], ["aurora a.txt"]); self.assertTrue((self.d / "aurora a.txt").exists())
    def test_desfazer_recusa_alterado_e_origem_ocupada(self):
        self.f("aurora a.txt"); self.f("aurora b.txt"); o.aplicar(self.plano(), ["g1"], self.dia)
        (self.d / "Aurora/aurora a.txt").write_text("editado"); self.f("aurora b.txt", "outro")
        m = {x["arquivo"]: x["motivo"] for x in o.desfazer(self.dia)["pendentes"]}
        self.assertEqual(m, {"aurora a.txt": "foi alterado depois de mover", "aurora b.txt": "a origem está ocupada"})
    def test_mudou_depois_do_plano(self):
        self.f("aurora a.txt"); p = self.plano(); self.f("aurora a.txt", "maior agora")
        self.assertEqual(o.aplicar(p, ["g1"], self.dia)["pulados"][0]["motivo"], "mudou depois do plano")
    def test_interrupcao_antes_e_depois_de_mover(self):
        self.f("aurora a.txt"); self.f("aurora b.txt"); p = self.plano(); real = o.mover_sem_sobrescrever; n = []
        def cai(a, b):
            n.append(1)
            if len(n) == 2: real(a, b); raise KeyboardInterrupt
            real(a, b)
        with mock.patch.object(o, "mover_sem_sobrescrever", cai), self.assertRaises(KeyboardInterrupt): o.aplicar(p, ["g1"], self.dia)
        self.assertEqual(sorted(o.desfazer(self.dia)["devolvidos"]), ["aurora a.txt", "aurora b.txt"])
    def test_plano_adulterado(self):
        self.f("aurora a.txt"); p = self.plano(); p["grupos"][0]["destino"] = "../fora"
        with self.assertRaises(o.Erro): o.aplicar(p, ["g1"], self.dia)
if __name__ == "__main__": unittest.main()
