import copy, json, sys, unittest
from pathlib import Path
B = Path(__file__).parents[1]; sys.path.insert(0, str(B / "scripts"))
from agregar import agregar
G = json.loads((B / "exemplos/guia.json").read_text("utf-8")); R = json.loads((B / "exemplos/retorno.json").read_text("utf-8"))
def ret(*ev, s="s9", rev=2):
    return {"v": 1, "sessao": s, "guia": "campanha", "rev": rev, "eventos": [dict(zip(("id", "passo", "tipo", "motivo"), (f"e{i}", *e))) for i, e in enumerate(ev)]}
class T(unittest.TestCase):
    def test_importar_duas_vezes_conta_uma(self):
        r = agregar([G], [R, copy.deepcopy(R)]); v = r["revisoes"][0]
        self.assertEqual((v["sessoes"], r["importacoes_repetidas"], v["passos"][0]["abriram_dica"]), (1, 1, 1)); self.assertEqual(v["passos"][0]["acao"], "sugerir_com_a_dica")
    def test_pulada_impede_sucesso(self): self.assertEqual(agregar([G], [ret(("p1", "pulei"), ("p2", "consegui"))])["revisoes"][0]["resultados"], {"com_etapa_pulada": 1})
    def test_dica_e_voltar_mantem_ajuda(self):
        r = ret(("p1", "consegui"), ("p2", "travei", "termo"), ("p2", "dica"), ("p1", "voltei"), ("p1", "consegui"), ("p2", "consegui"))
        self.assertEqual(agregar([G], [r])["revisoes"][0]["resultados"], {"com_dica": 1})
    def test_revisao_ausente_aguarda(self):
        r = agregar([G], [ret(("p1", "consegui"), rev=3)]); self.assertEqual(r["aguardando_guia"][0]["rev"], 3); self.assertEqual(r["estado"], "sem_dados")
    def test_revisoes_nao_se_misturam(self):
        g1 = copy.deepcopy(G); g1["rev"] = 1
        self.assertEqual([x["rev"] for x in agregar([G, g1], [R, ret(("p1", "travei", "outro"), rev=1)])["revisoes"]], [1, 2])
    def test_acoes(self):
        def acao(d, m):
            g = copy.deepcopy(G); g["etapas"][1].pop("dica"); g["etapas"][1].update({"dica": d} if d else {})
            return agregar([g], [ret(("p1", "consegui"), ("p2", "travei", m))])["revisoes"][0]["passos"][0]["acao"]
        self.assertEqual(acao(None, "local"), "perguntar_ao_autor"); self.assertEqual(acao("X", "acesso"), "resolver_acesso")
        self.assertEqual(acao(["X", "Y"], "local"), "autor_escolhe_dica"); self.assertEqual(acao("C:\\Users\\ana\\Artes", "local"), "perguntar_ao_autor")
    def test_transicao_impossivel(self):
        for r in (ret(("p2", "consegui")), ret(("p1", "dica")), ret(("p1", "parei"), ("p1", "consegui"))): self.assertEqual(len(agregar([G], [r])["recusados"]), 1)
if __name__ == "__main__": unittest.main()
