"""Contrato do guia (versão 1), usado por revisar-passo e project-handoff.

Este arquivo é idêntico nas duas skills para que cada uma funcione sozinha.
"""
import json, re
from pathlib import Path

ID = re.compile(r"[A-Za-z0-9_-]{1,64}$")
PRIVADO = re.compile(r"(?i)\b[a-z]:[\\/]+(?:users|documents and settings)[\\/]|/(?:home|Users)/[^/\s]+|\\\\[\w.-]+\\")
LIMITE = 256 * 1024


def ler_json(caminho):
    b = Path(caminho).read_bytes()
    if len(b) > LIMITE:
        raise ValueError("arquivo maior que 256 KB")
    return json.loads(b.decode("utf-8-sig"))


def inteiro(n):
    return type(n) is int and n > 0


def validar_guia(g):
    if not isinstance(g, dict) or type(g.get("v")) is not int or g["v"] != 1:
        raise ValueError("guia: versão desconhecida")
    if not isinstance(g.get("id"), str) or not ID.match(g["id"]) or not inteiro(g.get("rev")):
        raise ValueError("guia: id ou rev inválido")
    if not isinstance(g.get("titulo"), str) or not g["titulo"].strip():
        raise ValueError("guia: falta o título")
    es = g.get("etapas")
    if not isinstance(es, list) or not 1 <= len(es) <= 40:
        raise ValueError("guia: use de 1 a 40 etapas")
    ids = set()
    for e in es:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not ID.match(e["id"]) or e["id"] in ids:
            raise ValueError("guia: etapa com id inválido ou repetido")
        ids.add(e["id"])
        for c in ("instrucao", "resultado"):
            if not isinstance(e.get(c), str) or not e[c].strip():
                raise ValueError(f"guia: a etapa {e['id']} precisa de {c}")
        d = e.get("dica")
        ds = d if isinstance(d, list) else [d]
        if d is not None and (not ds or not all(isinstance(x, str) and x.strip() for x in ds)):
            raise ValueError(f"guia: dica inválida na etapa {e['id']}")
    return g


def dicas(etapa):
    d = etapa.get("dica")
    return list(dict.fromkeys(x.strip() for x in (d if isinstance(d, list) else [d] if d else [])))


def caminhos_privados(g):
    """IDs das etapas que citam uma pasta pessoal."""
    return [e["id"] for e in g["etapas"] if any(PRIVADO.search(t) for t in [e["instrucao"], e["resultado"], *dicas(e)])]
