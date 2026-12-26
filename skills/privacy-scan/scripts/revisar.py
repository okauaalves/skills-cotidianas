#!/usr/bin/env python3
"""Aponta possíveis dados pessoais em arquivos de texto, sem mostrar o trecho.

Só lê, não usa rede e não altera os arquivos analisados.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

LIMITE = 5 * 1024 * 1024


def _cpf(t):
    d = [int(c) for c in t if c.isdigit()]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    return all((sum(d[i] * (n + 1 - i) for i in range(n)) * 10 % 11) % 10 == d[n] for n in (9, 10))


def _cnpj(t):
    d = [int(c) for c in t if c.isdigit()]
    if len(d) != 14 or len(set(d)) == 1:
        return False
    for n in (12, 13):
        pesos = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2] if n == 12 else [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
        r = sum(a * b for a, b in zip(d, pesos)) % 11
        if d[n] != (0 if r < 2 else 11 - r):
            return False
    return True


def _luhn(t):
    d = [int(c) for c in t if c.isdigit()][::-1]
    return 13 <= len(d) <= 19 and len(set(d)) > 1 and sum(x if i % 2 == 0 else sum(divmod(2 * x, 10)) for i, x in enumerate(d)) % 10 == 0


# A ordem importa: um trecho já marcado não recebe uma segunda categoria.
PADROES = {
    "chave": (r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:sk|pk|rk)_live_\w{16,}|\bsk-[\w-]{20,}|\bgh[pousr]_\w{30,}|\bgithub_pat_\w{30,}|\bAKIA[A-Z0-9]{16}\b|\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}|(?i:\b(?:senha|password|secret|api[_-]?key|token)\b[\"']?\s*[:=]\s*[\"']?[^\s\"',;]{6,})",
              None, "retire do arquivo e troque a chave, porque ela pode já ter sido copiada"),
    "email": (r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", None, "remova ou troque por um exemplo"),
    "cnpj": (r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)", _cnpj, "confirme se pode ser compartilhado"),
    "cpf": (r"(?<![\d.])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)", _cpf, "remova ou cubra o número"),
    "cartao": (r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)", _luhn, "remova o número"),
    "telefone": (r"(?<![\d.])(?:\+?55[ -]?)?(?:\(\d{2}\)|\d{2})[ -]?9?\d{4}[ -]?\d{4}(?![\d.-]?\d)", None, "remova ou troque por um exemplo"),
    "cep": (r"(?<!\d)\d{5}-\d{3}(?!\d)", None, "avalie se o endereço precisa aparecer"),
}


def listar(caminhos):
    vistos = set()
    for c in caminhos:
        p = Path(c)
        if p.is_symlink():
            yield p, "link simbólico"
        elif p.is_dir():
            for q in sorted(p.rglob("*")):
                partes = q.relative_to(p).parts
                if {".git", "node_modules"} & set(partes) or (q.is_dir() and not q.is_symlink()):
                    continue
                if q.resolve() not in vistos:
                    vistos.add(q.resolve())
                    yield q, "link simbólico" if q.is_symlink() else None
        elif not p.exists():
            yield p, "não encontrado"
        elif p.resolve() not in vistos:
            vistos.add(p.resolve())
            yield p, None


def analisar(caminhos, categorias=None, dispensadas=()):
    categorias = categorias or list(PADROES)
    ruins = [c for c in categorias if c not in PADROES]
    if ruins:
        raise ValueError(f"Categoria desconhecida: {', '.join(ruins)}")
    achados, nao, n, disp = [], [], 0, 0
    for p, motivo in listar(caminhos):
        try:
            if motivo:
                raise ValueError(motivo)
            if p.stat().st_size > LIMITE:
                raise ValueError("maior que 5 MB")
            bruto = p.read_bytes()
            if b"\0" in bruto:
                raise ValueError("formato sem suporte")
            texto = bruto.decode("utf-8-sig")
        except UnicodeDecodeError:
            nao.append({"arquivo": p.as_posix(), "motivo": "não é texto UTF-8"}); continue
        except (OSError, ValueError) as e:
            nao.append({"arquivo": p.as_posix(), "motivo": str(e) if isinstance(e, ValueError) else "sem permissão de leitura"}); continue
        n += 1
        versao = hashlib.sha256(bruto).hexdigest()
        for li, linha in enumerate(texto.splitlines(), 1):
            ocupado = []
            for cat, (rx, valida, sug) in PADROES.items():
                if cat not in categorias:
                    continue
                for m in re.finditer(rx, linha):
                    if (valida and not valida(m.group())) or any(m.start() < f and m.end() > i for i, f in ocupado):
                        continue
                    ocupado.append(m.span())
                    # O id depende da versão do arquivo: se ele mudar, a dispensa cai.
                    oid = hashlib.sha256(f"{versao}|{p.as_posix()}|{li}|{m.start()}|{cat}".encode()).hexdigest()[:12]
                    if oid in dispensadas:
                        disp += 1
                    else:
                        achados.append({"id": oid, "arquivo": p.as_posix(), "linha": li, "coluna": m.start() + 1,
                                        "categoria": cat, "sugestao": sug})
    return {"v": 1, "estado": "revisar" if achados else ("incompleto" if nao or not n else "nada_encontrado"),
            "analisados": n, "achados": achados, "dispensados": disp, "nao_analisados": nao,
            "aviso": "Este relatório não garante que não existam dados pessoais."}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("caminhos", nargs="+")
    a.add_argument("--categorias", help="separadas por vírgula: " + ", ".join(PADROES))
    a.add_argument("--dispensas", help="arquivo com um id por linha")
    x = a.parse_args()
    try:
        ids = set()
        if x.dispensas:
            ids = {l.split("#")[0].strip() for l in Path(x.dispensas).read_text(encoding="utf-8").splitlines()} - {""}
        r = analisar(x.caminhos, [c.strip() for c in x.categorias.split(",")] if x.categorias else None, ids)
    except (OSError, ValueError) as e:
        print(json.dumps({"estado": "erro", "motivo": str(e)}, ensure_ascii=False)); return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["estado"] == "nada_encontrado" else 1


if __name__ == "__main__":
    sys.exit(main())
