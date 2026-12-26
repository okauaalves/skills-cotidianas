#!/usr/bin/env python3
"""Prepara a passagem de um projeto usando só os arquivos escolhidos.

conferir: levanta fatos da seleção sem reproduzir o conteúdo.
validar:  confere o guia final antes da entrega.
"""
import argparse, json, os, re, sys
from pathlib import Path
from urllib.parse import unquote
from guia import PRIVADO, caminhos_privados, ler_json, validar_guia

SEGREDO = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:sk|ghp|gho)[-_]\w{16,}|\bAKIA[A-Z0-9]{16}\b|\beyJ[\w-]{10,}\.eyJ|(?i:\b(?:senha|password|secret|api[_-]?key|token)\b[\"']?\s*[:=]\s*[\"']?[^\s\"',;]{6,})")


def conferir(raiz, arquivos, versao, objetivo):
    raiz = Path(raiz).resolve()
    if not raiz.is_dir():
        raise ValueError("pasta do projeto não encontrada")
    if not versao.strip() or not objetivo.strip():
        raise ValueError("informe a versão e o próximo objetivo")
    usados, fora, pend = [], [], []
    for a in dict.fromkeys(arquivos):
        p = raiz / a
        q = p.resolve()
        if raiz not in q.parents:
            fora.append({"arquivo": a, "motivo": "fora do projeto"})
        elif not q.is_file():
            fora.append({"arquivo": a, "motivo": "não é um arquivo existente; escolha arquivos, não pastas"})
        elif re.match(r"\.env(\.(?!example|sample|exemplo).*)?$", q.name):
            fora.append({"arquivo": a, "motivo": "configuração privada"})
        else:
            try:
                usados.append((q.relative_to(raiz).as_posix(), q.read_text(encoding="utf-8-sig")))
            except (UnicodeDecodeError, OSError):
                fora.append({"arquivo": a, "motivo": "não é texto UTF-8 legível"})
    sel = {n for n, _ in usados}
    fatos = []
    for n, t in usados:
        f = {"arquivo": n, "linhas": len(t.splitlines()), "titulos": []}
        for i, l in enumerate(t.splitlines(), 1):
            if SEGREDO.search(l):
                pend.append({"tipo": "possivel_segredo", "arquivo": n, "linha": i})
            if PRIVADO.search(l):
                pend.append({"tipo": "caminho_pessoal", "arquivo": n, "linha": i})
            if re.search(r"\b(TODO|FIXME)\b", l):
                pend.append({"tipo": "decisao_aberta", "arquivo": n, "linha": i})
            if n.lower().endswith(".md"):
                if re.match(r"#{1,3} ", l) and not SEGREDO.search(l) and not PRIVADO.search(l):
                    f["titulos"].append(l.lstrip("# ")[:100])
                for alvo in re.findall(r"\]\(\s*<?([^)\s>]+)", re.sub(r"`[^`]*`", "", l)):
                    if re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|#", alvo):
                        continue
                    c = unquote(alvo.split("#")[0])
                    ref = Path(os.path.normpath((raiz / n).parent / c))
                    if raiz not in ref.parents or not ref.exists():
                        pend.append({"tipo": "referencia_inexistente", "arquivo": n, "linha": i})
                    elif ref.is_file() and ref.relative_to(raiz).as_posix() not in sel:
                        pend.append({"tipo": "referencia_fora_da_selecao", "arquivo": n, "linha": i, "cita": ref.relative_to(raiz).as_posix()})
        if n.split("/")[-1] in ("package.json", "app.json"):
            try:
                j = json.loads(t)
                v = j.get("version") or (j.get("expo") or {}).get("version")
            except (ValueError, AttributeError):
                v = None
            if v:
                f["versao"] = v
                if v.lstrip("v") != versao.strip().lstrip("v"):
                    pend.append({"tipo": "versao_divergente", "arquivo": n, "no_arquivo": v, "informada": versao})
        fatos.append(f)
    return {"v": 1, "versao": versao, "objetivo": objetivo, "arquivos": fatos, "excluidos": fora, "pendencias": pend,
            "estado": "sem_dados" if not fatos else "com_pendencias" if pend or fora else "pronto"}


def validar(g):
    validar_guia(g)
    segredos = [e["id"] for e in g["etapas"] if SEGREDO.search(json.dumps(e, ensure_ascii=False))]
    priv = caminhos_privados(g)
    return {"v": 1, "estado": "corrigir" if segredos or priv else "valido", "etapas": len(g["etapas"]),
            "etapas_com_caminho_pessoal": priv, "etapas_com_possivel_segredo": segredos, "ensaio": "ainda não feito por outra pessoa"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("conferir"); p.add_argument("--projeto", required=True); p.add_argument("--versao", required=True)
    p.add_argument("--objetivo", required=True); p.add_argument("arquivos", nargs="+")
    p = s.add_parser("validar"); p.add_argument("guia")
    x = a.parse_args()
    try:
        r = conferir(x.projeto, x.arquivos, x.versao, x.objetivo) if x.cmd == "conferir" else validar(ler_json(x.guia))
    except (OSError, ValueError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["estado"] in ("pronto", "valido") else 1


if __name__ == "__main__":
    sys.exit(main())
