#!/usr/bin/env python3
"""Mostra em que passos do guia as pessoas precisaram de ajuda.

uso: agregar.py --guia guia.json [--guia guia-antigo.json] retorno1.json retorno2.json
"""
import argparse, json, sys
from guia import ID, caminhos_privados, dicas, inteiro, ler_json, validar_guia

TIPOS = {"consegui", "travei", "dica", "pulei", "voltei", "parei"}
MOTIVOS = {"local", "termo", "acesso", "outro"}


def percorrer(r, g):
    """Refaz a sessão evento por evento e recusa transições impossíveis."""
    ordem = [e["id"] for e in g["etapas"]]
    pos, parou, travado, ajuda, puladas, travas = 0, False, False, set(), set(), []
    for ev in r["eventos"]:
        t = ev["tipo"]
        if parou:
            raise ValueError("evento depois de parar")
        if t == "voltei":
            if pos == 0:
                raise ValueError("voltou antes da primeira etapa")
            pos, travado = pos - 1, False
            if ev["passo"] != ordem[pos]:
                raise ValueError("voltou para a etapa errada")
            continue
        if pos >= len(ordem) or ev["passo"] != ordem[pos]:
            raise ValueError("evento fora de ordem")
        p = ordem[pos]
        if t == "travei":
            travado = True
            travas.append((p, ev["motivo"]))
        elif t == "dica":
            if not travado:
                raise ValueError("dica aberta sem travar")
            if not dicas(g["etapas"][pos]):
                raise ValueError("dica aberta em etapa sem dica")
            ajuda.add(p)
        elif t == "parei":
            parou = True
        else:
            (puladas.add if t == "pulei" else puladas.discard)(p)
            pos, travado = pos + 1, False
    fim = ("interrompida" if parou else "em_curso" if pos < len(ordem) else "com_etapa_pulada" if puladas
           else "com_dica" if ajuda else "sem_ajuda")
    return fim, travas, ajuda, puladas


def validar_retorno(r):
    if not isinstance(r, dict) or type(r.get("v")) is not int or r["v"] != 1:
        raise ValueError("versão desconhecida")
    if not all(isinstance(r.get(c), str) and ID.match(r[c]) for c in ("sessao", "guia")) or not inteiro(r.get("rev")):
        raise ValueError("sessao, guia ou rev inválido")
    evs, vistos, unicos = r.get("eventos"), {}, []
    if not isinstance(evs, list) or len(evs) > 300:
        raise ValueError("use até 300 eventos")
    for e in evs:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str) or not ID.match(e["id"]) or e.get("tipo") not in TIPOS:
            raise ValueError("evento inválido")
        if e["tipo"] == "travei" and e.get("motivo") not in MOTIVOS:
            raise ValueError("motivo desconhecido")
        if e["id"] in vistos:
            if vistos[e["id"]] != e:
                raise ValueError("dois eventos diferentes com o mesmo id")
            continue
        vistos[e["id"]] = e
        unicos.append(e)
    return {**r, "eventos": unicos}


def agregar(guias, retornos):
    por_rev = {}
    for g in map(validar_guia, guias):
        if por_rev.setdefault((g["id"], g["rev"]), g) != g:
            raise ValueError("dois guias diferentes com o mesmo id e rev")
    sessoes, recusados, repetidos = {}, [], 0
    for n, bruto in enumerate(retornos, 1):
        try:
            r = validar_retorno(bruto)
        except ValueError as e:
            recusados.append({"retorno": n, "motivo": str(e)}); continue
        ant = sessoes.get(r["sessao"])
        if ant:
            a, b = ant["eventos"], r["eventos"]
            k = min(len(a), len(b))
            if (ant["guia"], ant["rev"]) != (r["guia"], r["rev"]) or a[:k] != b[:k]:
                recusados.append({"retorno": n, "motivo": "conflito com outra versão da mesma sessão"}); continue
            repetidos += 1
            if len(b) <= len(a):
                continue
        sessoes[r["sessao"]] = r
    revs, aguardando = {}, []
    for r in sessoes.values():
        k = (r["guia"], r["rev"])
        if k not in por_rev:
            aguardando.append({"sessao": r["sessao"], "guia": r["guia"], "rev": r["rev"]}); continue
        try:
            res = percorrer(r, por_rev[k])
        except ValueError as e:
            recusados.append({"sessao": r["sessao"], "motivo": str(e)}); continue
        revs.setdefault(k, []).append(res)
    saida = []
    for (gid, rev), lst in sorted(revs.items()):
        g, cont, passos = por_rev[(gid, rev)], {}, []
        priv = set(caminhos_privados(g))
        for fim, *_ in lst:
            cont[fim] = cont.get(fim, 0) + 1
        for e in g["etapas"]:
            motivos = {}
            for _, travas, _, _ in lst:
                for p, m in travas:
                    if p == e["id"]:
                        motivos[m] = motivos.get(m, 0) + 1
            pul = sum(e["id"] in x[3] for x in lst)
            if not motivos and not pul:
                continue
            ds = dicas(e)
            if set(motivos) == {"acesso"}:
                acao = "resolver_acesso"
            elif len(ds) > 1:
                acao = "autor_escolhe_dica"
            elif not ds or e["id"] in priv:
                acao = "perguntar_ao_autor"
            else:
                acao = "sugerir_com_a_dica"
            d = {"passo": e["id"], "frase": e["instrucao"], "sessoes_que_travaram": sum(any(p == e["id"] for p, _ in x[1]) for x in lst),
                 "motivos": motivos, "abriram_dica": sum(e["id"] in x[2] for x in lst), "pularam": pul, "acao": acao}
            if ds:
                d["dicas"] = ds
            if "acesso" in motivos and acao != "resolver_acesso":
                d["pendencia_acesso"] = True
            if e["id"] in priv:
                d["aviso"] = "a etapa cita uma pasta pessoal; não copie esse caminho para a sugestão"
            passos.append(d)
        saida.append({"guia": gid, "rev": rev, "sessoes": len(lst), "resultados": cont, "passos": passos})
    return {"v": 1, "revisoes": saida, "aguardando_guia": aguardando, "recusados": recusados, "importacoes_repetidas": repetidos,
            "estado": "sem_dados" if not saida else "parcial" if aguardando or recusados else "concluido"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--guia", action="append", required=True)
    a.add_argument("retornos", nargs="+")
    x = a.parse_args()
    try:
        r = agregar([ler_json(p) for p in x.guia], [ler_json(p) for p in x.retornos])
    except (OSError, ValueError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["estado"] == "concluido" else 1


if __name__ == "__main__":
    sys.exit(main())
