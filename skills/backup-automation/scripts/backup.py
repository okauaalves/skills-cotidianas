#!/usr/bin/env python3
"""Backup com restic e prova de restauração de uma amostra.

planejar -> copiar -> provar. Nunca lê, pede ou mostra a senha: o restic a
obtém de RESTIC_PASSWORD_FILE ou RESTIC_PASSWORD_COMMAND, definidos pela
pessoa. Não existe comando para apagar backups.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path


class Erro(Exception):
    pass


def restic(args, repo, cwd=None):
    exe = shutil.which("restic")
    if not exe:
        raise Erro("restic não está instalado. Veja https://restic.net")
    if not (os.environ.get("RESTIC_PASSWORD_FILE") or os.environ.get("RESTIC_PASSWORD_COMMAND")):
        raise Erro("Defina RESTIC_PASSWORD_FILE ou RESTIC_PASSWORD_COMMAND no seu terminal. Não envie a senha no chat.")
    return subprocess.run([exe, "-r", str(repo), "--json", *args], cwd=cwd, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def linhas_json(txt):
    for l in txt.splitlines():
        try:
            yield json.loads(l)
        except ValueError:
            pass


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def medir(origem):
    total = n = 0
    ilegiveis = []
    for base, _, arqs in os.walk(origem, onerror=lambda e: ilegiveis.append(str(e.filename))):
        for a in arqs:
            p = Path(base, a)
            try:
                if not p.is_symlink():
                    total += p.stat().st_size
                    n += 1
            except OSError:
                ilegiveis.append(str(p))
    return total, n, ilegiveis


def conferir(origem, repo):
    o = Path(origem).expanduser().resolve()
    if not o.is_dir():
        raise Erro(f"Origem não encontrada: {origem}")
    if "://" in repo or repo.split(":")[0] in ("s3", "sftp", "rest", "b2", "azure", "gs", "swift", "rclone"):
        return o, repo, None
    r = Path(repo).expanduser().resolve()
    if r == o or o in r.parents:
        raise Erro("O destino está dentro da origem. Escolha outra pasta, de preferência em outro disco.")
    return o, str(r), r


def planejar(origem, repo, limite_mb):
    o, repo, local = conferir(origem, repo)
    total, n, ruins = medir(o)
    r = {"v": 1, "origem": str(o), "destino": repo, "arquivos": n, "bytes_origem": total, "limite_mb": limite_mb,
         "ilegiveis": ruins, "avisos": []}
    if total > limite_mb * 1024 * 1024:
        r["avisos"].append("a origem passa do limite de espaço")
    if local is None:
        r["avisos"].append("destino remoto: espaço livre não verificado")
    else:
        base = local
        while not base.exists():
            base = base.parent
        r["bytes_livres"] = shutil.disk_usage(base).free
        if r["bytes_livres"] < total:
            r["avisos"].append("espaço livre menor que a origem")
        if base.stat().st_dev == o.stat().st_dev:
            r["avisos"].append("destino no mesmo disco da origem: não protege contra falha do disco")
    r["estado"] = "bloqueado" if any("limite" in a or "menor" in a for a in r["avisos"]) else "pronto"
    return r


def amostras(origem, nomes):
    res = []
    for n in nomes:
        p = (origem / n).resolve()
        if origem not in p.parents or not p.is_file():
            raise Erro(f"Amostra fora da origem ou inexistente: {n}")
        res.append(p.relative_to(origem).as_posix())
    return res


def copiar(origem, repo, limite_mb, nomes):
    pl = planejar(origem, repo, limite_mb)
    if pl["estado"] != "pronto":
        raise Erro("; ".join(pl["avisos"]))
    o, repo = Path(pl["origem"]), pl["destino"]
    am = amostras(o, nomes)
    antes = {a: sha(o / a) for a in am}
    p = restic(["backup", "."], repo, cwd=o)
    fim = next((x for x in linhas_json(p.stdout) if x.get("message_type") == "summary"), None)
    if p.returncode not in (0, 3) or not fim or not fim.get("snapshot_id"):
        raise Erro(f"O restic falhou (código {p.returncode}): {p.stderr.strip()[-400:]}")
    itens = []
    for a in am:
        try:
            igual = sha(o / a) == antes[a]
        except OSError:
            igual = False
        itens.append({"arquivo": a, "sha256": antes[a], "estavel": igual})
    # Código 3 do restic: snapshot criado, mas alguns arquivos não foram lidos.
    return {"v": 1, "estado": "copiado" if p.returncode == 0 else "copia_parcial", "origem": str(o), "destino": repo,
            "snapshot": fim["snapshot_id"], "arquivos": fim.get("total_files_processed"), "amostras": itens,
            "restauracao": "ainda não testada"}


def provar(rel):
    if rel.get("v") != 1:
        raise Erro("Relatório: versão desconhecida.")
    if not rel["amostras"]:
        raise Erro("O relatório não tem amostras. Copie de novo com --amostra.")
    chk = restic(["check"], rel["destino"])
    r = {"v": 1, "snapshot": rel["snapshot"], "copia": rel["estado"],
         "verificacao_repositorio": "ok" if chk.returncode == 0 else "falhou", "amostras": []}
    tmp = Path(tempfile.mkdtemp(prefix="restauracao-"))
    r["pasta_teste"] = str(tmp)
    for a in rel["amostras"]:
        item = {"arquivo": a["arquivo"]}
        if not a["estavel"]:
            item["resultado"] = "inconclusivo: o arquivo mudou durante a cópia"
        else:
            # Colchetes e asteriscos no nome seriam lidos como padrão pelo restic.
            padrao = "/" + "".join(f"\\{c}" if c in "*?[]\\" else c for c in a["arquivo"])
            p = restic(["restore", rel["snapshot"], "--target", str(tmp), "--include", padrao], rel["destino"])
            alvo = tmp / a["arquivo"]
            if p.returncode != 0 or not alvo.is_file():
                item["resultado"] = "não restaurado"
            else:
                item["resultado"] = "igual" if sha(alvo) == a["sha256"] else "diferente"
        r["amostras"].append(item)
    todas = all(i["resultado"] == "igual" for i in r["amostras"])
    r["estado"] = "amostra_restaurada" if todas and chk.returncode == 0 else "nao_comprovado"
    r["alcance"] = f"{len(r['amostras'])} arquivo(s) testado(s). O restante não foi restaurado neste teste."
    return r


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__)
    s = a.add_subparsers(dest="cmd", required=True)
    for n in ("planejar", "copiar"):
        p = s.add_parser(n)
        p.add_argument("--origem", required=True); p.add_argument("--destino", required=True)
        p.add_argument("--limite-mb", type=int, required=True)
        if n == "copiar":
            p.add_argument("--amostra", action="append", required=True); p.add_argument("--relatorio", required=True)
    p = s.add_parser("provar"); p.add_argument("relatorio")
    x = a.parse_args()
    try:
        if x.cmd == "planejar":
            r = planejar(x.origem, x.destino, x.limite_mb)
        elif x.cmd == "copiar":
            r = copiar(x.origem, x.destino, x.limite_mb, x.amostra)
            Path(x.relatorio).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            r = provar(json.loads(Path(x.relatorio).read_text(encoding="utf-8")))
    except (Erro, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["estado"] in ("pronto", "copiado", "amostra_restaurada") else 1


if __name__ == "__main__":
    sys.exit(main())
