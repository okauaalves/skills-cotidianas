#!/usr/bin/env python3
"""Compara duas versões de uma página pública e mostra o que mudou.

consultar: baixa a página (só domínios autorizados) e compara com a anterior.
registrar: compara um HTML ou texto já salvo, sem usar a rede.
"""
import argparse, difflib, hashlib, http.client, ipaddress, json, os, re, socket, ssl, sys, time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

AGENTE = "skills-cotidianas/1.0"
LIMITE = 2 * 1024 * 1024
INTERVALO = 60  # segundos entre consultas da mesma página


class Falha(Exception):
    pass


def validar_url(url, dominios):
    u = urlsplit(url)
    host = (u.hostname or "").lower().rstrip(".")
    if u.scheme not in ("http", "https") or not host or u.username or u.password:
        raise Falha("use um endereço http ou https, sem usuário e senha")
    if u.port not in (None, 80, 443):
        raise Falha("porta não permitida")
    if not any(host == d or host.endswith("." + d) for d in dominios):
        raise Falha(f"domínio não autorizado: {host}")
    return u, host


def ip_publico(ip):
    e = ipaddress.ip_address(ip.split("%")[0])
    e = getattr(e, "ipv4_mapped", None) or e
    return e.is_global and not e.is_multicast


def pedir(url, dominios):
    """Um pedido, sem seguir redirecionamento. Confere o IP em que conectou."""
    u, host = validar_url(url, dominios)
    porta = u.port or (443 if u.scheme == "https" else 80)
    ips = {i[4][0] for i in socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)}
    if not ips or not all(map(ip_publico, ips)):
        raise Falha("o endereço aponta para uma rede interna")
    c = (http.client.HTTPSConnection(host, porta, timeout=20, context=ssl.create_default_context())
         if u.scheme == "https" else http.client.HTTPConnection(host, porta, timeout=20))
    try:
        c.connect()
        if not ip_publico(c.sock.getpeername()[0]):
            raise Falha("o endereço aponta para uma rede interna")
        c.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""),
                  headers={"User-Agent": AGENTE, "Accept": "text/html,text/plain", "Accept-Encoding": "identity"})
        r = c.getresponse()
        corpo = r.read(LIMITE + 1)
        return r.status, {k.lower(): v for k, v in r.getheaders()}, corpo
    finally:
        c.close()


def permitido(url, dominios, pedir_fn):
    u = urlsplit(url)
    atual = f"{u.scheme}://{u.netloc}/robots.txt"
    for _ in range(4):
        st, cab, corpo = pedir_fn(atual, dominios)
        if st in (301, 302, 303, 307, 308) and cab.get("location"):
            atual = urljoin(atual, cab["location"]); continue
        break
    if st in (401, 403, 429) or st >= 500:
        return False
    if st != 200:
        return True
    rp = RobotFileParser()
    rp.parse(corpo.decode("utf-8", "replace").splitlines())
    return rp.can_fetch(AGENTE, url)


def baixar(url, dominios, pedir_fn=pedir):
    for _ in range(5):
        validar_url(url, dominios)
        if not permitido(url, dominios, pedir_fn):
            raise Falha("o robots.txt do site não permite esta consulta")
        st, cab, corpo = pedir_fn(url, dominios)
        if st in (301, 302, 303, 307, 308) and cab.get("location"):
            url = urljoin(url, cab["location"]); continue
        if st in (401, 403, 407, 429):
            raise Falha(f"o site pediu login ou bloqueou o acesso ({st})")
        if st != 200:
            raise Falha(f"página indisponível ({st})")
        if len(corpo) > LIMITE:
            raise Falha("página maior que 2 MB")
        tipo = cab.get("content-type", "text/html").lower()
        if not tipo.startswith(("text/html", "text/plain", "application/xhtml")):
            raise Falha("a página não é HTML nem texto")
        m = re.search(r"charset=[\"']?([\w-]+)", tipo) or re.search(r"charset=[\"']?([\w-]+)", corpo[:2048].decode("ascii", "ignore"))
        try:
            return url, corpo.decode(m[1] if m else "utf-8", "replace")
        except LookupError:
            return url, corpo.decode("utf-8", "replace")
    raise Falha("redirecionamentos demais")


class Texto(HTMLParser):
    PULA = {"script", "style", "noscript", "template", "svg"}
    BLOCO = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "br", "td", "th", "dt", "dd", "title", "ul", "ol", "table", "header", "footer", "main", "nav"}

    def __init__(self):
        super().__init__()
        self.pula, self.no_titulo, self.titulo, self.partes, self.senha = 0, False, "", [], False

    def handle_starttag(self, t, attrs):
        if t in self.PULA:
            self.pula += 1
        if t == "title" and not self.pula:
            self.no_titulo = True
        if t == "input" and (dict(attrs).get("type") or "").lower() == "password":
            self.senha = True
        if t in self.BLOCO:
            self.partes.append("\n")

    def handle_endtag(self, t):
        if t in self.PULA and self.pula:
            self.pula -= 1
        if t == "title":
            self.no_titulo = False
        if t in self.BLOCO:
            self.partes.append("\n")

    def handle_data(self, d):
        if self.no_titulo:
            self.titulo += d
        elif not self.pula:
            self.partes.append(d)


def extrair(html):
    if not re.search(r"<\s*(!doctype|html|body|head|p|div|h1|title)\b", html[:5000], re.I):
        return "", [" ".join(l.split()) for l in html.splitlines() if l.strip()], False
    x = Texto()
    x.feed(html); x.close()
    return " ".join(x.titulo.split()), [" ".join(l.split()) for l in "".join(x.partes).split("\n") if l.strip()], x.senha


def arquivo_da(url, pasta):
    return Path(pasta) / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".json")


def anterior(url, pasta):
    p = arquivo_da(url, pasta)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def comparar(url, html, pasta, campos=(), origem=None, agora=None):
    agora = agora or datetime.now(timezone.utc)
    titulo, linhas, senha = extrair(html)
    if senha:
        raise Falha("a página pede login")
    if not linhas:
        raise Falha("a página não trouxe texto; pode depender de JavaScript")
    ant = anterior(url, pasta)
    nova = {"v": 1, "url": url, "origem": origem or url, "titulo": titulo, "data": agora.isoformat(timespec="seconds"),
            "linhas": linhas, "html_sha256": hashlib.sha256(html.encode()).hexdigest()}
    r = {"v": 1, "url": url, "origem": nova["origem"], "titulo": titulo, "data": nova["data"]}
    if not ant:
        r.update(estado="primeira_referencia", linhas=len(linhas))
    else:
        r["data_anterior"] = ant["data"]
        mud = []
        for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, ant["linhas"], linhas, autojunk=False).get_opcodes():
            if op != "equal":
                a, d = " / ".join(ant["linhas"][a1:a2]), " / ".join(linhas[b1:b2])
                m = {"antes": a[:300], "depois": d[:300]}
                achou = [c for c in campos if c.lower() in " ".join([*ant["linhas"][max(0, a1 - 1):a2], *linhas[max(0, b1 - 1):b2]]).lower()]
                if achou:
                    m["campos"] = achou
                mud.append(m)
        mud.sort(key=lambda m: "campos" not in m)
        r["estado"] = "mudou" if mud else "so_visual" if ant["html_sha256"] != nova["html_sha256"] else "sem_mudanca"
        if mud:
            r["mudancas"] = mud
            r["conferir"] = "Abra a fonte e confirme antes de agir."
    Path(pasta).mkdir(parents=True, exist_ok=True)
    p = arquivo_da(url, pasta)
    tmp = p.with_suffix(".gravando")
    tmp.write_text(json.dumps(nova, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    for n in ("consultar", "registrar"):
        p = s.add_parser(n); p.add_argument("url"); p.add_argument("--pasta", required=True); p.add_argument("--campo", action="append", default=[])
        if n == "consultar":
            p.add_argument("--dominio", action="append", required=True)
        else:
            p.add_argument("--arquivo", required=True)
    x = a.parse_args()
    try:
        if x.cmd == "registrar":
            r = comparar(x.url, Path(x.arquivo).read_text(encoding="utf-8-sig"), x.pasta, x.campo)
        else:
            ant = anterior(x.url, x.pasta)
            if ant and time.time() - datetime.fromisoformat(ant["data"]).timestamp() < INTERVALO:
                raise Falha("consultada há menos de 1 minuto; espere um pouco")
            fim, html = baixar(x.url, [d.lower().strip(".") for d in x.dominio])
            r = comparar(x.url, html, x.pasta, x.campo, fim)
    except (Falha, OSError, ValueError, http.client.HTTPException) as e:
        # A referência anterior continua salva: falha de leitura não é "sem mudança".
        print(json.dumps({"v": 1, "url": x.url, "estado": "falha_leitura", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
