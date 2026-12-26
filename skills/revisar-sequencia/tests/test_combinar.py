import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
from combinar import combinar
def m(*v, **k): return {"v": 1, "grupo": "g1", "visiveis": [list(x) for x in v], **k}
class T(unittest.TestCase):
    def test_contrato(self): self.assertEqual(combinar(m(("i1", "p1", "escola"), ("i3", "p2", "turma"))), {"v": 1, "rever": [{"regra": "escola_turma", "pistas": ["p1", "p2"]}]})
    def test_mesma_imagem_ou_coberta(self):
        self.assertEqual(combinar(m(("i1", "p1", "escola"), ("i1", "p2", "turma")))["rever"], []); self.assertEqual(combinar(m(("i1", "p1", "escola")))["rever"], [])
    def test_telefone_em_tres(self): self.assertEqual(combinar(m(*[(f"i{n}", f"p{n}", "telefone") for n in (1, 2, 3)]))["rever"][0]["pistas"], ["p1", "p2", "p3"])
    def test_duas_escolas(self): self.assertEqual(combinar(m(("i1", "p1", "escola"), ("i2", "p2", "escola")))["rever"][0]["regra"], "confirmar_grupo")
    def test_vazio(self): self.assertEqual(combinar(m()), {"v": 1, "rever": [], "estado": "sem_dados"})
    def test_recusas(self):
        for x in ({"v": 2, "visiveis": []}, m(("i1", "p1", "escola"), ("i2", "p1", "turma")), m(("i1", "p1", "nome")), m(texto="Escola X"), m(("i1", "Escola Horizonte", "escola"))):
            with self.assertRaises(ValueError): combinar(x)
if __name__ == "__main__": unittest.main()
