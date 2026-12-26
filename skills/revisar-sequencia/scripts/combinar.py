#!/usr/bin/env python3
"""Mostra quais pistas se completam em prints diferentes de um mesmo grupo.

Recebe só classes e IDs. Nomes, imagens e textos não entram aqui.
"""
import json, re, sys

CLASSES = {"escola", "turma", "horario", "telefone", "email"}
ID = re.compile(r"[A-Za-z0-9_-]{1,64}$")


def combinar(m):
    if not isinstance(m, dict) or type(m.get("v")) is not int or m["v"] != 1:
        raise ValueError("versão desconhecida")
    if set(m) - {"v", "grupo", "visiveis"}:
        raise ValueError("campo não permitido: envie só v, grupo e visiveis")
    vis = m.get("visiveis")
    if not isinstance(vis, list):
        raise ValueError("visiveis precisa ser uma lista")
    if not vis:
        return {"v": 1, "rever": [], "estado": "sem_dados"}
    if not isinstance(m.get("grupo"), str) or not ID.match(m["grupo"]):
        raise ValueError("grupo inválido")
    ids, por = set(), {}
    for x in vis:
        if not (isinstance(x, list) and len(x) == 3 and all(isinstance(t, str) for t in x)):
            raise ValueError("cada pista deve ser [imagem, pista, classe]")
        img, pista, classe = x
        if not ID.match(img) or not ID.match(pista):
            raise ValueError("id fora do formato")
        if pista in ids:
            raise ValueError("id de pista repetido")
        if classe not in CLASSES:
            raise ValueError("classe fora do vocabulário")
        ids.add(pista)
        por.setdefault(classe, []).append((img, pista))
    rever = []
    e, t = por.get("escola", []), por.get("turma", [])
    if any(a[0] != b[0] for a in e for b in t):
        rever.append({"regra": "escola_turma", "pistas": [p for _, p in e + t]})
    if len(e) > 1:
        rever.append({"regra": "confirmar_grupo", "pistas": [p for _, p in e]})
    for c in ("telefone", "email"):
        if len({i for i, _ in por.get(c, [])}) > 1:
            rever.append({"regra": f"{c}_em_varias", "pistas": [p for _, p in por[c]]})
    return {"v": 1, "rever": rever}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        bruto = open(sys.argv[1], encoding="utf-8-sig").read() if len(sys.argv) > 1 else sys.stdin.read()
        r = combinar(json.loads(bruto))
    except (OSError, ValueError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
