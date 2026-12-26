#!/usr/bin/env python3
"""Confere se outra pessoa conseguiria rodar um projeto. Leitura estática.

Não instala dependências, não executa nada do repositório e não usa rede.
Cada item sai como presente, ausente ou nao_verificado, com a evidência.
"""
import argparse, json, os, re, sys
from pathlib import Path
from urllib.parse import unquote

FORA = {".git", "node_modules", "vendor", "dist", "build", ".next", "__pycache__", ".venv", "venv"}
SEGREDO = re.compile(r"(?i)\b(senha|password|secret|token|api[_-]?key)\b\s*[:=]\s*\S+|\beyJ[\w.-]{20,}|\b(?:sk|ghp|gho)[-_]\w{16,}")
SENSIVEIS = re.compile(r"(?i)(\.(jks|keystore|p12|pfx|p8|pem|key)$|^\.env(\.(?!example|sample|template|exemplo).+)?$|^id_(rsa|ed25519)$|^credentials\.json$)")


def curto(t):
    t = SEGREDO.sub("[oculto]", " ".join(t.split()))
    return t[:117] + "..." if len(t) > 120 else t


def ler(p):
    try:
        return p.read_text(encoding="utf-8-sig") if p.stat().st_size < 2_000_000 else None
    except (OSError, UnicodeDecodeError):
        return None


def checar(raiz):
    raiz = Path(raiz).resolve()
    if not raiz.is_dir():
        raise ValueError(f"Pasta não encontrada: {raiz}")
    arqs, sem_acesso, itens = [], [], []
    for b, ds, fs in os.walk(raiz, onerror=lambda e: sem_acesso.append(Path(e.filename).relative_to(raiz).as_posix())):
        ds[:] = sorted(d for d in ds if d not in FORA and not Path(b, d).is_symlink())
        arqs += [Path(b, f).relative_to(raiz).as_posix() for f in sorted(fs)]
    falta = "nao_verificado" if sem_acesso else "ausente"

    def item(nome, estado, ev=(), nota=None):
        d = {"item": nome, "estado": estado, "evidencias": list(ev)[:5]}
        if nota:
            d["nota"] = nota
        itens.append(d)

    leia = next((a for a in arqs if "/" not in a and re.match(r"(?i)readme(\.|$)", a)), None)
    txt = ler(raiz / leia) if leia else None
    if not leia:
        item("readme", falta)
    elif txt is None:
        item("readme", "nao_verificado", [{"arquivo": leia}], "não foi possível ler")
    else:
        item("readme", "presente", [{"arquivo": leia, "trecho": curto(next((l for l in txt.splitlines() if l.strip()), ""))}])

    lic = next((a for a in arqs if "/" not in a and re.match(r"(?i)(licen[cs]e|copying|licen[cç]a)(\.|$)", a)), None)
    declarada = None
    if "package.json" in arqs:
        try:
            v = json.loads(ler(raiz / "package.json") or "").get("license")
            declarada = v if isinstance(v, str) else None
        except (ValueError, AttributeError):
            pass
    ev = ([{"arquivo": lic, "trecho": curto((ler(raiz / lic) or "").strip().split("\n")[0])}] if lic else []) + \
         ([{"arquivo": "package.json", "trecho": f"license: {declarada}"}] if declarada else [])
    item("licenca", "presente" if ev else falta, ev)

    def secao(nome, rx):
        if txt is None:
            item(nome, "nao_verificado" if leia else falta, nota="depende do README")
            return
        cerca, ev = False, []
        for i, l in enumerate(txt.splitlines(), 1):
            if l.lstrip().startswith("```"):
                cerca = not cerca
            if re.search(rx, l if cerca else " ".join(re.findall(r"`([^`]+)`", l)), re.I):
                ev.append({"arquivo": leia, "linha": i, "trecho": curto(l)})
        item(nome, "presente" if ev else "ausente", ev)

    secao("instalacao_documentada", r"\b(npm (i|install|ci)|npx|yarn( install)?|pnpm|bun (i|install)|pip3? install|poetry install|uv (sync|pip)|docker|composer install|bundle install|cargo (build|install)|go (build|install)|mvn|gradlew?|git clone)\b")
    secao("testes_documentados", r"\b((npm|pnpm|yarn|bun)( run)? test|pytest|unittest|jest|vitest|cargo test|go test|mvn test|dotnet test|playwright test|python3? \S*test\w*\.py|make test)\b")
    t = [a for a in arqs if re.search(r"(?i)(^|/)(__tests__|tests?|spec)/|[._-](test|spec)\.\w+$|(^|/)test_\w+\.py$", a)]
    item("arquivos_de_teste", "presente" if t else falta, [{"arquivo": a} for a in t], "prova só que o arquivo existe; nada foi executado" if t else None)
    e = [a for a in arqs if re.search(r"(?i)(^|/)(examples?|exemplos?|demos?|fixtures)/|\.env\.(example|sample|exemplo)$", a)]
    item("exemplos", "presente" if e else falta, [{"arquivo": a} for a in e])

    if txt is None:
        item("arquivos_citados", "nao_verificado", nota="depende do README")
    else:
        quebrados, ok, inacessivel, cerca = [], 0, [], False
        for i, l in enumerate(txt.splitlines(), 1):
            if l.lstrip().startswith("```"):
                cerca = not cerca
            if cerca:
                continue
            l2 = re.sub(r"`[^`]*`", "", l)
            for alvo in re.findall(r"\]\(\s*<?([^)\s>]+)", l2) + re.findall(r"(?:src|href)=[\"']([^\"']+)", l2):
                if re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|#", alvo):
                    continue
                c = unquote(alvo.split("#")[0].split("?")[0]).lstrip("/")
                if not c:
                    continue
                q = Path(os.path.normpath(raiz / c))
                if raiz != q and raiz not in q.parents:
                    quebrados.append({"arquivo": leia, "linha": i, "trecho": f"aponta para fora do projeto: {curto(alvo)}"})
                elif any(c == s or c.startswith(s + "/") for s in sem_acesso):
                    inacessivel.append({"arquivo": leia, "linha": i, "trecho": curto(alvo)})
                elif q.exists():
                    ok += 1
                else:
                    quebrados.append({"arquivo": leia, "linha": i, "trecho": f"não existe: {curto(alvo)}"})
        if quebrados:
            item("arquivos_citados", "ausente", quebrados, f"{len(quebrados)} citação(ões) sem arquivo")
        elif inacessivel:
            item("arquivos_citados", "nao_verificado", inacessivel)
        else:
            item("arquivos_citados", "presente", nota=f"{ok} arquivo(s) citado(s) e encontrado(s)" if ok else "o README não cita arquivos locais")

    s = [a for a in arqs if SENSIVEIS.search(a.split("/")[-1])]
    r = {"v": 1, "itens": itens, "pastas_sem_acesso": sem_acesso,
         "aviso": "Leitura estática. Não é um selo de qualidade nem de segurança."}
    if s:
        r["confira_antes_de_publicar"] = [{"arquivo": a, "motivo": "o nome sugere chave ou configuração privada"} for a in s]
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("pasta")
    try:
        r = checar(a.parse_args().pasta)
    except (OSError, ValueError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
