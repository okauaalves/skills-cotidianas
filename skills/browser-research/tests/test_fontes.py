import sys, tempfile, unittest
from pathlib import Path
from unittest import mock
B = Path(__file__).parents[1]; sys.path.insert(0, str(B / "scripts"))
import fontes as f
U = "https://example.com/edital"; H = {"content-type": "text/html"}
class T(unittest.TestCase):
    def setUp(self): self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p = self.t.name
    def ex(self, n): return (B / f"exemplos/edital-{n}.html").read_text("utf-8")
    def test_mudanca_de_prazo(self):
        self.assertEqual(f.comparar(U, self.ex("antes"), self.p)["estado"], "primeira_referencia"); r = f.comparar(U, self.ex("depois"), self.p, ["prazo"])
        self.assertEqual(r["mudancas"], [{"antes": "Prazo: 10/01/2027", "depois": "Prazo: 17/01/2027", "campos": ["prazo"]}])
    def test_so_visual_e_sem_mudanca(self):
        a = self.ex("antes"); f.comparar(U, a, self.p); self.assertEqual(f.comparar(U, a, self.p)["estado"], "sem_mudanca")
        self.assertEqual(f.comparar(U, a.replace("<p>", '<p class="x">'), self.p)["estado"], "so_visual")
    def test_falha_preserva_referencia(self):
        f.comparar(U, self.ex("antes"), self.p)
        for h in ("<html><body><form><input type=password>Entrar</form></body></html>", "<html><body></body></html>"):
            with self.assertRaises(f.Falha): f.comparar(U, h, self.p)
        self.assertIn("Prazo: 10/01/2027", f.anterior(U, self.p)["linhas"])
    def rede(self, mapa): return lambda u, d: mapa.get(u, (404, {}, b""))
    def test_redirecionamento_para_fora(self):
        with self.assertRaisesRegex(f.Falha, "não autorizado"): f.baixar(U, ["example.com"], self.rede({U: (302, {"location": "https://outro.test/"}, b"")}))
    def test_bloqueio_robots_e_indisponivel(self):
        R = "https://example.com/robots.txt"
        for m, t in (({U: (403, H, b"")}, "login ou bloqueou"), ({U: (503, H, b"")}, "indisponível"), ({R: (200, H, b"User-agent: *\nDisallow: /"), U: (200, H, b"x")}, "robots")):
            with self.assertRaisesRegex(f.Falha, t): f.baixar(U, ["example.com"], self.rede(m))
        self.assertEqual(f.baixar(U, ["example.com"], self.rede({U: (200, H, b"<p>oi</p>")}))[1], "<p>oi</p>")
    def test_rede_interna_e_urls(self):
        with mock.patch.object(f.socket, "getaddrinfo", return_value=[(0, 0, 0, "", ("10.0.0.1", 443))]), self.assertRaisesRegex(f.Falha, "rede interna"): f.pedir(U, ["example.com"])
        for u in ("file:///etc/passwd", "https://example.com.outro.test/", "https://a:b@example.com/", "https://example.com:8080/"):
            with self.assertRaises(f.Falha): f.validar_url(u, ["example.com"])
if __name__ == "__main__": unittest.main()
