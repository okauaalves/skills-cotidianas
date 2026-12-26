#!/usr/bin/env python3
"""Organiza uma pasta por projeto: planejar -> aplicar (com aprovação) -> desfazer.

Só usa a biblioteca padrão. "planejar" apenas lê; "aplicar" move somente os
grupos aprovados e registra cada passo em um diário para poder desfazer.
"""
import argparse, hashlib, json, os, re, sys, unicodedata
from datetime import datetime
from pathlib import Path

INCOMPLETOS = {".crdownload", ".part", ".partial", ".download", ".opdownload", ".tmp", ".!ut"}
CODIGO = re.compile(r"(?<![a-z0-9])(?:pedido|ped|order|nota|nf|nfe|os|proposta)[ _.#-]*(\d{3,})(?!\d)")
DATAS = [
    (re.compile(r"(?<!\d)(20\d\d)[-_.]?(\d\d)[-_.]?(\d\d)(?!\d)"), (1, 2, 3)),
    (re.compile(r"(?<!\d)(\d\d)[-_.](\d\d)[-_.](20\d\d)(?!\d)"), (3, 2, 1)),
]
PROIBIDOS = set('<>:"/\\|?*')


class Erro(Exception):
    pass


def normal(t):
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def codigo(nome):
    m = CODIGO.search(normal(nome))
    return m.group(1) if m else None


def data(nome):
    for rx, (a, m, d) in DATAS:
        for x in rx.finditer(nome):
            try:
                return datetime(int(x[a]), int(x[m]), int(x[d])).strftime("%Y-%m-%d")
            except ValueError:
                pass
    return None


def ler_regras(caminho):
    if not caminho:
        return []
    r = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
    if not isinstance(r, dict) or r.get("v") != 1:
        raise Erro("Regras: use a versão 1.")
    vistos = set()
    for p in r.get("projetos", []):
        n = p.get("nome", "")
        if (not n or n != n.strip() or n.endswith(".") or set(n) & PROIBIDOS or n in (".", "..")):
            raise Erro(f"Nome de projeto inválido: {n!r}")
        if normal(n) in vistos:
            raise Erro(f"Projeto repetido: {n!r}")
        vistos.add(normal(n))
        if not p.get("contem") or not all(isinstance(t, str) and t.strip() for t in p["contem"]):
            raise Erro(f"O projeto {n!r} precisa de termos em 'contem'.")
    return r.get("projetos", [])


def tem_termo(nome, termo):
    # Palavra inteira: "os" não deve casar com "fotos".
    return re.search(r"(?<![a-z0-9])" + re.escape(normal(termo.strip())) + r"(?![a-z0-9])", normal(nome))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def salvar(p, dados):
    p = Path(p)
    tmp = p.with_name(p.name + ".gravando")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)


def planejar(pasta, regras=None):
    raiz = Path(pasta).expanduser().resolve()
    if not raiz.is_dir():
        raise Erro(f"Pasta não encontrada: {pasta}")
    projetos, itens, ignorados = ler_regras(regras), [], []
    for p in sorted(raiz.iterdir(), key=lambda x: x.name):
        if p.is_symlink():
            ignorados.append({"arquivo": p.name, "motivo": "link simbólico"})
        elif p.is_dir():
            ignorados.append({"arquivo": p.name, "motivo": "subpasta"})
        elif not p.is_file():
            ignorados.append({"arquivo": p.name, "motivo": "não é arquivo comum"})
        elif p.suffix.lower() in INCOMPLETOS:
            ignorados.append({"arquivo": p.name, "motivo": "download incompleto"})
        elif p.name.startswith("."):
            ignorados.append({"arquivo": p.name, "motivo": "arquivo oculto"})
        else:
            s = p.stat()
            itens.append({"arquivo": p.name, "bytes": s.st_size, "mtime_ns": s.st_mtime_ns,
                          "cod": codigo(p.name), "data": data(p.name),
                          "proj": [x["nome"] for x in projetos if any(tem_termo(p.name, t) for t in x["contem"])]})
    # Mesmo código E mesma data: provavelmente o mesmo pedido, com qualquer extensão.
    pares = {}
    for i in itens:
        if i["cod"] and i["data"]:
            pares.setdefault((i["cod"], i["data"]), []).append(i)
    grupos, usados = [], set()

    def novo(membros, pasta_destino, motivo, certo, opcoes=None):
        g = {"id": f"g{len(grupos) + 1}", "destino": pasta_destino, "motivo": motivo,
             "situacao": "pronto" if certo else "confirmar", "itens": []}
        if opcoes:
            g["opcoes"] = opcoes
        for m in membros:
            usados.add(m["arquivo"])
            g["itens"].append({k: m[k] for k in ("arquivo", "bytes", "mtime_ns")})
        grupos.append(g)

    for (c, d), ms in pares.items():
        if len(ms) < 2:
            continue
        nomes = sorted({n for m in ms for n in m["proj"]})
        if len(nomes) == 1:
            todos = all(m["proj"] for m in ms)
            novo(ms, nomes[0], f"pedido {c} de {d}" + ("" if todos else "; só parte cita o projeto"), todos)
        elif nomes:
            novo(ms, None, f"pedido {c} de {d} cita mais de um projeto", False, nomes)
        else:
            novo(ms, f"Pedido {c} {d}", f"mesmo código {c} e mesma data {d}", False)
    por_projeto = {}
    for i in itens:
        if i["arquivo"] in usados:
            continue
        if len(i["proj"]) == 1:
            por_projeto.setdefault(i["proj"][0], []).append(i)
        elif i["proj"]:
            novo([i], None, "o nome cita mais de um projeto", False, i["proj"])
    for n, ms in por_projeto.items():
        novo(ms, n, "o nome cita o projeto", True)
    for g in grupos:
        for it in g["itens"]:
            it["colisao"] = bool(g["destino"]) and os.path.lexists(raiz / g["destino"] / it["arquivo"])
    return {"v": 1, "pasta": str(raiz), "grupos": grupos, "ignorados": ignorados,
            "sem_regra": [i["arquivo"] for i in itens if i["arquivo"] not in usados]}


def validar_plano(plano):
    if not isinstance(plano, dict) or plano.get("v") != 1:
        raise Erro("Plano: versão desconhecida.")
    ids = [g["id"] for g in plano["grupos"]]
    if len(ids) != len(set(ids)):
        raise Erro("Plano: grupos com id repetido.")
    for g in plano["grupos"]:
        d = g["destino"]
        if d is not None and (not d or d in (".", "..") or set(d) & PROIBIDOS):
            raise Erro(f"Destino inválido no grupo {g['id']}.")
        for i in g["itens"]:
            if Path(i["arquivo"]).name != i["arquivo"] or i["arquivo"] in ("", ".", "..") or "\\" in i["arquivo"]:
                raise Erro("Plano: nome de arquivo inválido.")


def mover_sem_sobrescrever(origem, destino):
    """Nunca substitui o destino, nem se ele surgir no último instante."""
    if os.name == "nt":
        os.rename(origem, destino)  # no Windows, falha se o destino existir
        return
    try:
        os.link(origem, destino)
    except FileExistsError:
        raise
    except OSError:  # sistema de arquivos sem hard link (exFAT, por exemplo)
        if os.path.lexists(destino):
            raise FileExistsError(destino)
        os.rename(origem, destino)
        return
    os.unlink(origem)


def aplicar(plano, aprovados, diario, destinos=None):
    validar_plano(plano)
    raiz, diario = Path(plano["pasta"]), Path(diario)
    if diario.exists():
        raise Erro("Esse diário já existe. Escolha outro nome para não perder o histórico.")
    destinos = destinos or {}
    por_id = {g["id"]: g for g in plano["grupos"]}
    faltando = [a for a in [*aprovados, *destinos] if a not in por_id]
    if faltando:
        raise Erro(f"Grupos inexistentes: {', '.join(faltando)}")
    for gid in aprovados:
        d = destinos.get(gid, por_id[gid]["destino"])
        if d is None:
            raise Erro(f"O grupo {gid} precisa de um destino: use --destino {gid}=Nome")
        if not d.strip() or d in (".", "..") or set(d) & PROIBIDOS:
            raise Erro(f"Destino inválido para {gid}.")
    reg = {"v": 1, "pasta": str(raiz), "movimentos": []}
    salvar(diario, reg)
    pulados = []
    for gid in dict.fromkeys(aprovados):
        g = por_id[gid]
        nome = destinos.get(gid, g["destino"])
        pasta = raiz / nome
        if pasta.is_symlink() or (pasta.exists() and not pasta.is_dir()):
            pulados += [{"arquivo": i["arquivo"], "motivo": "o destino não é uma pasta comum"} for i in g["itens"]]
            continue
        for i in g["itens"]:
            o, d = raiz / i["arquivo"], pasta / i["arquivo"]
            motivo = None
            if o.is_symlink() or not o.is_file():
                motivo = "não está mais na origem"
            elif (o.stat().st_size, o.stat().st_mtime_ns) != (i["bytes"], i["mtime_ns"]):
                motivo = "mudou depois do plano"
            elif os.path.lexists(d):
                motivo = "já existe no destino"
            if motivo:
                pulados.append({"arquivo": i["arquivo"], "motivo": motivo})
                continue
            pasta.mkdir(exist_ok=True)
            if pasta.stat().st_dev != o.stat().st_dev:
                pulados.append({"arquivo": i["arquivo"], "motivo": "destino em outra unidade"})
                continue
            m = {"origem": i["arquivo"], "destino": f"{nome}/{i['arquivo']}", "sha256": sha(o), "estado": "iniciado"}
            reg["movimentos"].append(m)
            salvar(diario, reg)  # registra a intenção antes de mover
            try:
                mover_sem_sobrescrever(o, d)
                m["estado"] = "movido"
            except OSError as e:
                m["estado"] = "falhou"
                pulados.append({"arquivo": i["arquivo"], "motivo": f"falha ao mover: {type(e).__name__}"})
            salvar(diario, reg)
    return {"estado": "concluido" if not pulados else "parcial",
            "movidos": [m["destino"] for m in reg["movimentos"] if m["estado"] == "movido"],
            "pulados": pulados, "diario": str(diario)}


def desfazer(diario):
    reg = json.loads(Path(diario).read_text(encoding="utf-8"))
    if reg.get("v") != 1:
        raise Erro("Diário: versão desconhecida.")
    raiz, voltou, pend = Path(reg["pasta"]), [], []
    for m in reversed(reg["movimentos"]):
        if m["estado"] not in ("movido", "iniciado"):
            continue
        partes = Path(m["destino"]).parts
        if Path(m["origem"]).name != m["origem"] or len(partes) != 2 or ".." in partes:
            raise Erro("Diário: caminho inválido.")
        o, d = raiz / m["origem"], raiz / m["destino"]
        tem_o, tem_d = os.path.lexists(o), os.path.lexists(d)
        if m["estado"] == "iniciado" and tem_o and not tem_d:
            m["estado"] = "nao_movido"  # interrompido antes de mover
        elif m["estado"] == "iniciado" and tem_o and tem_d and os.path.samefile(o, d):
            os.unlink(d)  # interrompido no meio: os dois nomes são o mesmo arquivo
            m["estado"] = "desfeito"
            voltou.append(m["origem"])
        elif not tem_d:
            pend.append({"arquivo": m["origem"], "motivo": "não está mais no destino"})
        elif d.is_symlink() or sha(d) != m["sha256"]:
            pend.append({"arquivo": m["origem"], "motivo": "foi alterado depois de mover"})
        elif tem_o:
            pend.append({"arquivo": m["origem"], "motivo": "a origem está ocupada"})
        else:
            try:
                mover_sem_sobrescrever(d, o)
                m["estado"] = "desfeito"
                voltou.append(m["origem"])
            except OSError as e:
                pend.append({"arquivo": m["origem"], "motivo": f"falha: {type(e).__name__}"})
        salvar(diario, reg)
    return {"estado": "concluido" if not pend else "parcial", "devolvidos": voltou, "pendentes": pend}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__)
    s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("planejar"); p.add_argument("pasta"); p.add_argument("--regras"); p.add_argument("--saida")
    p = s.add_parser("aplicar"); p.add_argument("plano"); p.add_argument("--aprovar", required=True, help="ids separados por vírgula")
    p.add_argument("--destino", action="append", default=[], metavar="ID=NOME"); p.add_argument("--diario", required=True)
    p = s.add_parser("desfazer"); p.add_argument("diario")
    x = a.parse_args()
    try:
        if x.cmd == "planejar":
            r = planejar(x.pasta, x.regras)
            if x.saida:
                salvar(x.saida, r)
        elif x.cmd == "aplicar":
            if any("=" not in t for t in x.destino):
                raise Erro("Use --destino ID=NOME")
            r = aplicar(json.loads(Path(x.plano).read_text(encoding="utf-8")),
                        [t.strip() for t in x.aprovar.split(",") if t.strip()], x.diario,
                        dict(t.split("=", 1) for t in x.destino))
        else:
            r = desfazer(x.diario)
    except (Erro, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r.get("estado") != "parcial" else 1


if __name__ == "__main__":
    sys.exit(main())
