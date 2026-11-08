#!/usr/bin/env python3
"""MyAcademy - lê cursos, aulas e arquivos de uma pasta.

Como rodar:  python myacademy.py --pasta D:/Cursos"""

import argparse
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))

# Tipos de arquivo que o programa reconhece
VIDEO = {".mp4", ".m4v", ".webm"}
ATIVIDADE = {".html", ".htm"}
EXTS = VIDEO | ATIVIDADE | {".md", ".vtt"}


# =====================================================================
# 1) LER AS PASTAS (funciona sem internet e sem instalar nada)
# =====================================================================
def chave_natural(texto):
    """Ordem natural: "Aula 2" vem antes de "Aula 10"."""
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", texto)]


def limpar_nome(nome):
    """Tira o número de ordem: "01 - Introdução" vira "Introdução"."""
    return re.sub(r"^\s*\d+\s*-\s*", "", nome).strip() or nome


def agrupar_itens(arquivos):
    """Junta arquivos de mesmo nome (aula.mp4 + aula.vtt + aula.md) em um único item."""
    bases = {}
    for nome in arquivos:
        base, ext = os.path.splitext(nome)
        if ext.lower() in EXTS and ext.lower() != ".vtt":
            bases.setdefault(base, {"base": base, "vtts": [], "mp4": None, "md": None, "html": None})
    for nome in arquivos:
        base, ext = os.path.splitext(nome)
        ext = ext.lower()
        if ext not in EXTS:
            continue
        if ext == ".vtt":                       # legenda: "aula.pt-BR.vtt" pertence a "aula"
            lingua = "und"
            if base not in bases:
                m = re.match(r"^(.*)\.([A-Za-z]{2,3}(?:-[A-Za-z0-9]+)?)$", base)
                if m and m.group(1) in bases:
                    base, lingua = m.group(1), m.group(2)
            if base in bases:
                bases[base]["vtts"].append((lingua, nome))
            continue
        item = bases[base]
        if ext in VIDEO:
            item["mp4"] = nome
        elif ext in ATIVIDADE:
            item["html"] = nome
        else:
            item["md"] = nome
    itens = []
    for base in sorted(bases, key=chave_natural):
        item = bases[base]
        item["tipo"] = "video" if item["mp4"] else ("atividade" if item["html"] else "leitura")
        item["titulo"] = limpar_nome(base)
        itens.append(item)
    return itens


def nomes_do_item(item):
    """Todos os arquivos que formam o item."""
    return [item[k] for k in ("mp4", "md", "html") if item[k]] + [n for _, n in item["vtts"]]


def ler_curso(pasta, nome, raiz):
    """Lê uma pasta de curso: cada pasta com arquivos dentro vira uma aula."""
    achados = []
    for dirpath, dirnames, filenames in os.walk(pasta):
        dirnames[:] = sorted((d for d in dirnames if not d.startswith(".")), key=chave_natural)
        arqs = [f for f in filenames if os.path.splitext(f)[1].lower() in EXTS and f.lower() != "head.md"]
        if arqs:
            achados.append((dirpath, arqs))
    achados.sort(key=lambda x: chave_natural(os.path.relpath(x[0], pasta)))

    def partes_de(dirpath):
        rel = os.path.relpath(dirpath, pasta)
        return [] if rel == "." else rel.split(os.sep)

    aulas = []
    for dirpath, arqs in achados:
        partes = partes_de(dirpath)
        grupo = ""
        rotulo = " / ".join(limpar_nome(p) for p in partes) or "Aulas"
        itens = agrupar_itens(arqs)
        for item in itens:
            item["pasta"] = dirpath
            item["tam"] = sum(os.path.getsize(os.path.join(dirpath, n)) for n in nomes_do_item(item))
        aulas.append({"nome": rotulo, "grupo": grupo, "pasta": dirpath, "rel": os.path.relpath(dirpath, raiz).replace(os.sep, "/"), "itens": itens})
    return {"nome": nome, "pasta": pasta, "rel": os.path.relpath(pasta, raiz).replace(os.sep, "/"), "aulas": aulas}


def ler_biblioteca(pasta, modo="cursos"):
    """Devolve a lista de cursos de uma pasta.
    Cada subpasta é um curso.
    """
    pasta = os.path.abspath(pasta)
    cursos = []
    for sub in sorted(os.listdir(pasta), key=chave_natural):
        caminho = os.path.join(pasta, sub)
        if os.path.isdir(caminho) and not sub.startswith("."):
            curso = ler_curso(caminho, limpar_nome(sub), pasta)
            if curso["aulas"]:
                cursos.append(curso)
    return cursos


def mostrar(cursos):
    """Imprime no terminal o que foi encontrado."""
    for c in cursos:
        n = sum(len(a["itens"]) for a in c["aulas"])
        mb = sum(i["tam"] for a in c["aulas"] for i in a["itens"]) / 1e6
        print(f"\n{c['nome']}  ({len(c['aulas'])} aulas, {n} etapas, {mb:.1f} MB)")
        for a in c["aulas"]:
            print(f"   - {a['nome']}")
            for i in a["itens"]:
                print(f"        [{i['tipo']}] {i['titulo']}")


def main():
    ap = argparse.ArgumentParser(description="MyAcademy - lê uma pasta de cursos")
    ap.add_argument("--pasta", required=True, help="pasta que contém seus cursos")
    a = ap.parse_args()
    if not os.path.isdir(a.pasta):
        sys.exit("Essa pasta não existe: " + a.pasta)
    mostrar(ler_biblioteca(a.pasta))


if __name__ == "__main__":
    main()
