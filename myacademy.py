#!/usr/bin/env python3
"""MyAcademy - toca os vídeos no navegador, com legendas.

Como rodar:  python myacademy.py --pasta D:/Cursos"""

import argparse
import os
import re
import sys
import html
import json
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))

# Tipos de arquivo que o programa reconhece
VIDEO = {".mp4", ".m4v", ".webm"}
ATIVIDADE = {".html", ".htm"}
EXTS = VIDEO | ATIVIDADE | {".md", ".vtt"}
TIPOS_MIDIA = {".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".vtt": "text/vtt; charset=utf-8",
               ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8"}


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



# =====================================================================
# 2) GUARDAR OS DADOS
# =====================================================================
CURSOS = []     # lista de cursos na memória (some quando o programa fecha)
ITENS = {}      # id -> item
ORDEM = {}      # id do curso -> ids dos itens na ordem


def carregar_memoria(cursos):
    """Numera cursos, aulas e itens para podermos usar ids nos endereços (/curso/1, /aula/7)."""
    CURSOS.clear(); ITENS.clear(); ORDEM.clear()
    id_aula = id_item = 0
    for id_curso, c in enumerate(cursos, 1):
        c["id"], ORDEM[id_curso] = id_curso, []
        for a in c["aulas"]:
            id_aula += 1
            a["id"] = id_aula
            for it in a["itens"]:
                id_item += 1
                it.update(id=id_item, curso_id=id_curso, aula_nome=a["nome"])
                ITENS[id_item] = it
                ORDEM[id_curso].append(id_item)
        CURSOS.append(c)


def listar_cursos():
    return [{"id": c["id"], "nome": c["nome"], "n": sum(len(a["itens"]) for a in c["aulas"])} for c in CURSOS]


def obter_curso(cid):
    return next((c for c in CURSOS if c["id"] == cid), None)


def obter_item(iid):
    it = ITENS.get(iid)
    if not it:
        return None
    ordem = ORDEM[it["curso_id"]]
    k = ordem.index(iid)
    return dict(it, curso=obter_curso(it["curso_id"])["nome"], anterior=ordem[k - 1] if k else None,
                proximo=ordem[k + 1] if k + 1 < len(ordem) else None)




# =====================================================================
# SERVIDOR WEB
# =====================================================================
def esc(texto):
    return html.escape(str(texto if texto is not None else ""))


def mmss(seg):
    seg = int(seg or 0)
    return f"{seg // 60}:{seg % 60:02d}"


def fmt_min(seg):
    m = int((seg or 0) // 60)
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def pagina(titulo, corpo, extra=""):
    """Moldura comum de todas as páginas."""
    marca = '<a href="/"><strong>MyAcademy</strong></a>'
    menu = '<a href="/">Início</a>'
    busca = ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)} - MyAcademy</title>
{extra}
</head>
<body>
<header>
{marca}
<nav>{menu}</nav>
{busca}
</header>
<main>
{corpo}
</main>
</body>
</html>"""


def pagina_inicio():
    cursos = listar_cursos()
    corpo = "<h1>Seus cursos</h1>"
    if not cursos:
        corpo += "<p>Nenhum curso encontrado. Confira a pasta informada.</p>"
    itens = ""
    for c in cursos:
        off = ""
        extra = ""
        itens += f'<li class="cartao"><a href="/curso/{c["id"]}">{esc(c["nome"])}</a> <span class="mudo">{c["n"]} etapas</span>{extra}{off}</li>\n'
    return pagina("Início", corpo + f'<ul class="cursos">{itens}</ul>')


def linha_item(it):
    marca = ""
    titulo = f'<a href="/aula/{it["id"]}">{esc(it["titulo"])}</a>'
    return f'<li class="{"feito" if it.get("feito") else ""}">{marca}{titulo} <span class="mudo">{esc(it["tipo"])}</span></li>'


def pagina_curso(cid):
    cu = obter_curso(cid)
    if not cu:
        return None
    corpo = f'<p><a href="/">Início</a></p><h1>{esc(cu["nome"])}</h1>'
    for a in cu["aulas"]:
        corpo += f'<h2>{esc(a["nome"])}</h2><ol>' + "".join(linha_item(i) for i in a["itens"]) + "</ol>"
    return pagina(cu["nome"], corpo)




def pagina_item(iid):
    it = obter_item(iid)
    if not it:
        return None
    corpo = f'<p><a href="/">Início</a> / <a href="/curso/{it["curso_id"]}">{esc(it["curso"])}</a></p><h1>{esc(it["titulo"])}</h1>'
    if it["mp4"]:
        faixas = "".join(f'<track kind="subtitles" srclang="{esc(l if len(l) >= 2 and l != "und" else "pt")}" label="{esc(l)}" src="/media/{iid}/vtt/{esc(n)}"{" default" if k == 0 else ""}>'
                         for k, (l, n) in enumerate(it["vtts"]))
        corpo += f'<video controls preload="metadata" width="100%" src="/media/{iid}/video">{faixas}</video>'
    if it["html"]:
        corpo += f'<iframe src="/media/{iid}/html" sandbox="allow-scripts" width="100%" height="600"></iframe>'
    if it["md"]:
        try:
            with open(os.path.join(it["pasta"], it["md"]), encoding="utf-8", errors="replace") as f:
                corpo += f'<pre class="texto">{esc(f.read(200000))}</pre>'
        except OSError:
            corpo += "<p>Não consegui abrir o texto (o disco está conectado?).</p>"
    nav = ""
    if it["anterior"]:
        nav += f'<a href="/aula/{it["anterior"]}">← Anterior</a> '
    if it["proximo"]:
        nav += f'<a href="/aula/{it["proximo"]}">Próxima →</a>'
    corpo += f"<p>{nav}</p>"
    scripts = ""
    return pagina(it["titulo"], corpo, scripts)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):          # silencia o log de cada requisição
        pass

    def enviar(self, corpo, tipo="text/html; charset=utf-8", codigo=200, extra=None):
        if isinstance(corpo, str):
            corpo = corpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def nao_achei(self):
        self.enviar(pagina("Não encontrado", "<h1>Página não encontrada</h1><p><a href='/'>Voltar ao início</a></p>"), codigo=404)

    def redirecionar(self, destino):
        self.send_response(303)
        self.send_header("Location", destino)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def enviar_arquivo(self, caminho, tipo):
        """Envia um arquivo aceitando 'Range' - é isso que permite pular para o meio do vídeo."""
        try:
            tam = os.path.getsize(caminho)
        except OSError:
            return self.enviar("Arquivo indisponível (o disco está conectado?)", "text/plain; charset=utf-8", 404)
        ini, fim, codigo = 0, tam - 1, 200
        faixa = self.headers.get("Range")
        if faixa:
            m = re.match(r"bytes=(\d*)-(\d*)", faixa)
            if m and (m.group(1) or m.group(2)):
                if m.group(1):
                    ini = int(m.group(1))
                    if m.group(2):
                        fim = min(int(m.group(2)), tam - 1)
                else:                                   # "bytes=-500": os últimos 500 bytes
                    ini = max(0, tam - int(m.group(2)))
                if ini > fim or ini >= tam:
                    return self.enviar("", codigo=416, extra={"Content-Range": f"bytes */{tam}"})
                codigo = 206
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fim - ini + 1))
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
        self.end_headers()
        with open(caminho, "rb") as f:
            f.seek(ini)
            restante = fim - ini + 1
            while restante > 0:
                bloco = f.read(min(65536, restante))
                if not bloco:
                    break
                try:
                    self.wfile.write(bloco)
                except (BrokenPipeError, ConnectionResetError):   # você fechou a aba no meio
                    break
                restante -= len(bloco)

    def midia(self, partes):
        """/media/<id>/video   /media/<id>/vtt/<arquivo>   /media/<id>/html"""
        it = obter_item(int(partes[1])) if len(partes) > 2 and partes[1].isdigit() else None
        if not it:
            return self.nao_achei()
        if partes[2] == "video" and it["mp4"]:
            return self.enviar_arquivo(os.path.join(it["pasta"], it["mp4"]), TIPOS_MIDIA.get(os.path.splitext(it["mp4"])[1].lower(), "video/mp4"))
        if partes[2] == "html" and it["html"]:
            return self.enviar_arquivo(os.path.join(it["pasta"], it["html"]), "text/html; charset=utf-8")
        if partes[2] == "vtt" and len(partes) > 3 and partes[3] in [n for _, n in it["vtts"]]:   # só serve arquivos que pertencem ao item
            return self.enviar_arquivo(os.path.join(it["pasta"], partes[3]), TIPOS_MIDIA[".vtt"])
        self.nao_achei()

    def do_GET(self):
        url = urlparse(self.path)
        partes = [p for p in unquote(url.path).split("/") if p]
        qs = parse_qs(url.query)
        try:
            if not partes:
                return self.enviar(pagina_inicio())
            if partes[0] == "curso" and len(partes) > 1 and partes[1].isdigit():
                p = pagina_curso(int(partes[1]))
                return self.enviar(p) if p else self.nao_achei()
            if partes[0] == "aula" and len(partes) > 1 and partes[1].isdigit():
                p = pagina_item(int(partes[1]))
                return self.enviar(p) if p else self.nao_achei()
            if partes[0] == "media":
                return self.midia(partes)
            self.nao_achei()
        except Exception as e:  # noqa
            self.enviar(pagina("Erro", f"<h1>Algo deu errado</h1><pre>{esc(type(e).__name__)}: {esc(e)}</pre>"), codigo=500)


def main():
    ap = argparse.ArgumentParser(description="MyAcademy - biblioteca de estudos offline")
    ap.add_argument("--pasta", help="pasta que contém seus cursos (cada subpasta é um curso)")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--nao-abrir", action="store_true", help="não abre o navegador sozinho")
    a = ap.parse_args()

    if not a.pasta or not os.path.isdir(a.pasta):
        sys.exit("Use: python myacademy.py --pasta \"D:\\Cursos\"")
    print("Lendo as pastas...")
    carregar_memoria(ler_biblioteca(a.pasta))

    srv = None
    for porta in range(a.porta, a.porta + 10):         # se a porta estiver ocupada, tenta a próxima
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
            break
        except OSError:
            continue
    if srv is None:
        sys.exit("Não consegui abrir nenhuma porta.")
    srv.daemon_threads = True
    url = f"http://localhost:{porta}"
    print("=" * 56)
    print(" MyAcademy rodando em:", url)
    print(" Para encerrar, feche esta janela ou pressione Ctrl+C.")
    print("=" * 56)
    if not a.nao_abrir:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")


if __name__ == "__main__":
    main()
