#!/usr/bin/env python3
"""MyAcademy - identidade visual no site e no terminal.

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
import hashlib
import sqlite3
import threading
import datetime
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))

# Tipos de arquivo que o programa reconhece
VIDEO = {".mp4", ".m4v", ".webm"}
ATIVIDADE = {".html", ".htm"}
EXTS = VIDEO | ATIVIDADE | {".md", ".vtt"}
TIPOS_MIDIA = {".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".vtt": "text/vtt; charset=utf-8",
               ".html": "text/html; charset=utf-8", ".htm": "text/html; charset=utf-8"}
LIMITE_FEITO = 0.92   # assistiu 92% do vídeo? Conta como concluído.
LIM_DIA = 300         # um "dia de estudo" tem pelo menos 5 minutos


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
    """Lê uma pasta de curso: cada pasta com arquivos dentro vira uma aula.
    Se o curso tem pastas dentro de pastas, a pasta de primeiro nível vira um MÓDULO.
    """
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

    modulos = {partes_de(d)[0] for d, _ in achados if len(partes_de(d)) >= 2}   # pastas de 1º nível que têm pastas dentro
    aulas = []
    for dirpath, arqs in achados:
        partes = partes_de(dirpath)
        grupo = ""
        if len(partes) >= 2:
            grupo, rotulo = limpar_nome(partes[0]), " / ".join(limpar_nome(p) for p in partes[1:])
        elif len(partes) == 1 and partes[0] in modulos:
            grupo, rotulo = limpar_nome(partes[0]), "Aulas do módulo"
        elif len(partes) == 1:
            grupo, rotulo = ("Outras aulas" if modulos else ""), limpar_nome(partes[0])
        else:
            grupo, rotulo = ("Outras aulas" if modulos else ""), "Aulas"
        itens = agrupar_itens(arqs)
        for item in itens:
            item["pasta"] = dirpath
            item["tam"] = sum(os.path.getsize(os.path.join(dirpath, n)) for n in nomes_do_item(item))
        aulas.append({"nome": rotulo, "grupo": grupo, "pasta": dirpath, "rel": os.path.relpath(dirpath, raiz).replace(os.sep, "/"), "itens": itens})
    return {"nome": nome, "pasta": pasta, "rel": os.path.relpath(pasta, raiz).replace(os.sep, "/"), "aulas": aulas}


def ler_biblioteca(pasta, modo="cursos"):
    """Devolve a lista de cursos de uma pasta.
    modo "cursos": cada subpasta é um curso.  modo "curso": a própria pasta já é o curso.
    """
    pasta = os.path.abspath(pasta)
    if modo == "curso":
        return [ler_curso(pasta, os.path.basename(pasta) or pasta, pasta)]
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
_local = threading.local()


def db():
    """Uma conexão SQLite por thread (o servidor atende várias abas ao mesmo tempo)."""
    c = getattr(_local, "c", None)
    if c is None:
        c = sqlite3.connect(os.path.join(AQUI, "myacademy.db"), timeout=30)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        _local.c = c
    return c


def iniciar_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS cursos(id INTEGER PRIMARY KEY, lib_id INT, rel TEXT, nome TEXT,
        nome_norm TEXT, ord INT, visto INT, UNIQUE(lib_id, rel));
    CREATE TABLE IF NOT EXISTS aulas(id INTEGER PRIMARY KEY, curso_id INT, rel TEXT, nome TEXT, grupo TEXT,
        pasta TEXT, ord INT, visto INT, UNIQUE(curso_id, rel));
    CREATE TABLE IF NOT EXISTS itens(id INTEGER PRIMARY KEY, chave TEXT UNIQUE, pid TEXT, curso_id INT, aula_id INT,
        seq INT, titulo TEXT, titulo_norm TEXT, tipo TEXT, mp4 TEXT, md TEXT, html TEXT, vtts TEXT, tam INT,
        conteudo_norm TEXT, visto INT);
    CREATE INDEX IF NOT EXISTS ix_itens_curso ON itens(curso_id, seq);
    CREATE INDEX IF NOT EXISTS ix_itens_pid ON itens(pid);
    CREATE TABLE IF NOT EXISTS progresso(pid TEXT PRIMARY KEY, pos REAL DEFAULT 0, dur REAL DEFAULT 0,
        feito INT DEFAULT 0, atualizado REAL);
    CREATE TABLE IF NOT EXISTS notas(id INTEGER PRIMARY KEY, pid TEXT, t REAL, texto TEXT, texto_norm TEXT, criado REAL);
    CREATE INDEX IF NOT EXISTS ix_notas_pid ON notas(pid);
    CREATE TABLE IF NOT EXISTS estudo(dia TEXT, pid TEXT, seg REAL DEFAULT 0, PRIMARY KEY(dia, pid));
    CREATE TABLE IF NOT EXISTS config(chave TEXT PRIMARY KEY, valor TEXT);
    CREATE TABLE IF NOT EXISTS bibliotecas(id INTEGER PRIMARY KEY, nome TEXT, pasta TEXT UNIQUE, modo TEXT DEFAULT 'cursos');
    """)
    c.commit()


def norm(texto):
    """Minúsculas e sem acento: "Introdução" vira "introducao" (busca fica mais esperta)."""
    texto = unicodedata.normalize("NFKD", texto or "")
    return "".join(ch for ch in texto if not unicodedata.combining(ch)).lower()


def texto_do_item(item):
    """Texto para a busca: o .md da aula e a primeira legenda."""
    partes = []
    try:
        if item.get("md"):
            with open(os.path.join(item["pasta"], item["md"]), encoding="utf-8", errors="replace") as f:
                partes.append(f.read(20000))
        if item["vtts"]:
            with open(os.path.join(item["pasta"], item["vtts"][0][1]), encoding="utf-8", errors="replace") as f:
                partes += [l for l in f.read(60000).splitlines() if l.strip() and "-->" not in l and not l.startswith("WEBVTT")]
    except OSError:
        pass
    return norm(" ".join(partes))


def gravar_biblioteca(lib_id, cursos):
    """Grava (ou atualiza) os cursos no banco. O que sumiu das pastas é apagado no final."""
    c = db()
    gen = int(time.time() * 1000)
    for ordem, cu in enumerate(cursos):
        c.execute("""INSERT INTO cursos(lib_id,rel,nome,nome_norm,ord,visto) VALUES(?,?,?,?,?,?)
            ON CONFLICT(lib_id,rel) DO UPDATE SET nome=excluded.nome,nome_norm=excluded.nome_norm,ord=excluded.ord,visto=excluded.visto""",
                  (lib_id, cu["rel"], cu["nome"], cu["nome"].lower(), ordem, gen))
        curso_id = c.execute("SELECT id FROM cursos WHERE lib_id=? AND rel=?", (lib_id, cu["rel"])).fetchone()[0]
        seq = 0
        for n_aula, a in enumerate(cu["aulas"]):
            c.execute("""INSERT INTO aulas(curso_id,rel,nome,grupo,pasta,ord,visto) VALUES(?,?,?,?,?,?,?)
                ON CONFLICT(curso_id,rel) DO UPDATE SET nome=excluded.nome,grupo=excluded.grupo,pasta=excluded.pasta,ord=excluded.ord,visto=excluded.visto""",
                      (curso_id, a["rel"], a["nome"], a["grupo"], a["pasta"], n_aula, gen))
            aula_id = c.execute("SELECT id FROM aulas WHERE curso_id=? AND rel=?", (curso_id, a["rel"])).fetchone()[0]
            total_aula = sum(i["tam"] for i in a["itens"])
            for it in a["itens"]:
                seq += 1
                # "pid" identifica o conteúdo (não o caminho): se você mover a pasta, o progresso continua valendo
                pid = hashlib.sha1(f"{a['nome']}|{it['base']}|{total_aula}|{it['tam']}".encode()).hexdigest()[:16]
                vtts = json.dumps(it["vtts"])
                conteudo = texto_do_item(dict(it, vtts=it["vtts"]))
                c.execute("""INSERT INTO itens(chave,pid,curso_id,aula_id,seq,titulo,titulo_norm,tipo,mp4,md,html,vtts,tam,conteudo_norm,visto)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(chave) DO UPDATE SET pid=excluded.pid,curso_id=excluded.curso_id,
                    aula_id=excluded.aula_id,seq=excluded.seq,titulo=excluded.titulo,titulo_norm=excluded.titulo_norm,tipo=excluded.tipo,
                    mp4=excluded.mp4,md=excluded.md,html=excluded.html,vtts=excluded.vtts,tam=excluded.tam,conteudo_norm=excluded.conteudo_norm,visto=excluded.visto""",
                          (f"{lib_id}|{a['rel']}|{it['base']}", pid, curso_id, aula_id, seq, it["titulo"], it["titulo"].lower(), it["tipo"],
                           it.get("mp4"), it.get("md"), it.get("html"), vtts, it["tam"], conteudo, gen))
    c.execute("DELETE FROM itens WHERE visto<>? AND curso_id IN (SELECT id FROM cursos WHERE lib_id=?)", (gen, lib_id))
    c.execute("DELETE FROM aulas WHERE visto<>? AND curso_id IN (SELECT id FROM cursos WHERE lib_id=?)", (gen, lib_id))
    c.execute("DELETE FROM cursos WHERE visto<>? AND lib_id=?", (gen, lib_id))
    c.commit()


def item_de(r):
    """Transforma uma linha do banco em um dicionário de item."""
    d = {"id": r["id"], "titulo": r["titulo"], "tipo": r["tipo"], "mp4": r["mp4"], "md": r["md"], "html": r["html"],
         "vtts": json.loads(r["vtts"] or "[]"), "pasta": r["apasta"], "curso_id": r["curso_id"], "pid": r["pid"], "seq": r["seq"]}
    d.update(pos=r["ppos"] or 0, dur=r["pdur"] or 0, feito=bool(r["pfeito"]))
    return d


SQL_PROG = "LEFT JOIN progresso p ON p.pid=i.pid"
CAMPOS_PROG = ", p.pos AS ppos, p.dur AS pdur, p.feito AS pfeito"


def listar_cursos():
    fracao = "SUM(CASE WHEN p.feito=1 THEN 1.0 WHEN p.dur>0 THEN MIN(p.pos/p.dur,0.99) ELSE 0 END)"
    sql = f"""SELECT cu.id, cu.nome, cu.lib_id, COUNT(i.id) AS n, {fracao} AS feito
        FROM cursos cu JOIN itens i ON i.curso_id=cu.id {SQL_PROG} GROUP BY cu.id ORDER BY cu.lib_id, cu.ord"""
    return [{"id": r["id"], "nome": r["nome"], "n": r["n"], "lib_id": r["lib_id"],
             "pct": round(100 * (r["feito"] or 0) / r["n"], 1) if r["n"] else 0} for r in db().execute(sql)]


def obter_curso(cid):
    cu = db().execute("SELECT * FROM cursos WHERE id=?", (cid,)).fetchone()
    if not cu:
        return None
    aulas, ordem = {}, []
    for r in db().execute(f"""SELECT i.*, a.id AS aid, a.nome AS anome, a.grupo AS agrupo, a.pasta AS apasta {CAMPOS_PROG}
            FROM itens i JOIN aulas a ON a.id=i.aula_id {SQL_PROG} WHERE i.curso_id=? ORDER BY i.seq""", (cid,)):
        if r["aid"] not in aulas:
            aulas[r["aid"]] = {"id": r["aid"], "nome": r["anome"], "grupo": r["agrupo"] or "", "itens": []}
            ordem.append(r["aid"])
        aulas[r["aid"]]["itens"].append(item_de(r))
    return {"id": cu["id"], "nome": cu["nome"], "lib_id": cu["lib_id"], "aulas": [aulas[a] for a in ordem]}


def obter_item(iid):
    r = db().execute(f"""SELECT i.*, a.pasta AS apasta, cu.nome AS curso {CAMPOS_PROG}
        FROM itens i JOIN aulas a ON a.id=i.aula_id JOIN cursos cu ON cu.id=i.curso_id {SQL_PROG} WHERE i.id=?""", (iid,)).fetchone()
    if not r:
        return None
    d = item_de(r)
    ant = db().execute("SELECT id FROM itens WHERE curso_id=? AND seq<? ORDER BY seq DESC LIMIT 1", (r["curso_id"], r["seq"])).fetchone()
    prox = db().execute("SELECT id FROM itens WHERE curso_id=? AND seq>? ORDER BY seq LIMIT 1", (r["curso_id"], r["seq"])).fetchone()
    return dict(d, curso=r["curso"], anterior=ant["id"] if ant else None, proximo=prox["id"] if prox else None)



# =====================================================================
# 3) PROGRESSO: onde você parou
# =====================================================================
def salvar_progresso(iid, pos=None, dur=None, feito=None):
    it = obter_item(iid)
    if not it:
        return False
    c = db()
    if feito is not None:                                     # botão "marcar como concluída"
        c.execute("""INSERT INTO progresso(pid,pos,dur,feito,atualizado) VALUES(?,?,?,?,?) ON CONFLICT(pid) DO UPDATE SET
            feito=excluded.feito, atualizado=excluded.atualizado""", (it["pid"], 0, 0, 1 if feito else 0, time.time()))
    else:
        pos, dur = float(pos or 0), float(dur or 0)
        ja = c.execute("SELECT feito FROM progresso WHERE pid=?", (it["pid"],)).fetchone()
        terminou = bool(ja and ja["feito"]) or (dur > 0 and pos / dur >= LIMITE_FEITO)
        c.execute("""INSERT INTO progresso(pid,pos,dur,feito,atualizado) VALUES(?,?,?,?,?) ON CONFLICT(pid) DO UPDATE SET
            pos=excluded.pos, dur=excluded.dur, feito=excluded.feito, atualizado=excluded.atualizado""",
                  (it["pid"], pos, dur, 1 if terminou else 0, time.time()))
    c.commit()
    return True


def continuar():
    """O item em que você parou por último (ou o próximo, se aquele já foi concluído)."""
    r = db().execute("""SELECT i.id, i.curso_id, i.seq, p.feito FROM progresso p JOIN itens i ON i.pid=p.pid
        ORDER BY p.atualizado DESC LIMIT 1""").fetchone()
    if not r:
        return None
    iid = r["id"]
    if r["feito"]:
        prox = db().execute("SELECT id FROM itens WHERE curso_id=? AND seq>? ORDER BY seq LIMIT 1", (r["curso_id"], r["seq"])).fetchone()
        if not prox:
            return None
        iid = prox["id"]
    return obter_item(iid)


# =====================================================================
# 4) ANOTAÇÕES
# =====================================================================
def notas_do_item(pid):
    return db().execute("SELECT * FROM notas WHERE pid=? ORDER BY (t IS NULL), t, criado", (pid,)).fetchall()


# =====================================================================
# 5) TEMPO DE ESTUDO E METAS
# =====================================================================
def config_get(chave, padrao):
    r = db().execute("SELECT valor FROM config WHERE chave=?", (chave,)).fetchone()
    return r["valor"] if r else padrao


def config_set(chave, valor):
    db().execute("INSERT INTO config(chave,valor) VALUES(?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor", (chave, str(valor)))
    db().commit()


def estudo_por_dia():
    return {r["dia"]: r["seg"] for r in db().execute("SELECT dia, SUM(seg) AS seg FROM estudo GROUP BY dia")}


def sequencia(mapa):
    """Quantos dias seguidos você estudou (hoje conta se já passou de 5 minutos)."""
    dia = datetime.date.today()
    if mapa.get(dia.isoformat(), 0) < LIM_DIA:
        dia -= datetime.timedelta(days=1)
    n = 0
    while mapa.get(dia.isoformat(), 0) >= LIM_DIA:
        n += 1
        dia -= datetime.timedelta(days=1)
    return n


# =====================================================================
# 6) VÁRIAS PASTAS (discos diferentes) E MODOS DE LEITURA
# =====================================================================
ESTADO = {"ativo": False, "msg": ""}
_trava = threading.Lock()


def escanear(lib_id):
    """Lê uma pasta cadastrada. Roda em uma thread para não travar o site."""
    def trabalho():
        with _trava:
            ESTADO.update(ativo=True, msg="Lendo as pastas...")
            try:
                lib = db().execute("SELECT * FROM bibliotecas WHERE id=?", (lib_id,)).fetchone()
                if lib and os.path.isdir(lib["pasta"]):
                    gravar_biblioteca(lib_id, ler_biblioteca(lib["pasta"], lib["modo"]))
            except Exception as e:  # noqa
                ESTADO["msg"] = f"Erro: {e}"
            finally:
                ESTADO["ativo"] = False
                db().close()
                _local.c = None
    threading.Thread(target=trabalho, daemon=True).start()


def adicionar_biblioteca(pasta, nome="", modo="cursos"):
    pasta = os.path.abspath(os.path.expanduser((pasta or "").strip().strip('"')))
    if not os.path.isdir(pasta):
        return None, "Essa pasta não existe. Confira o caminho."
    modo = modo if modo in ("cursos", "curso") else "cursos"
    c = db()
    c.execute("INSERT OR IGNORE INTO bibliotecas(nome,pasta,modo) VALUES(?,?,?)", (nome or os.path.basename(pasta) or pasta, pasta, modo))
    c.commit()
    lib_id = c.execute("SELECT id FROM bibliotecas WHERE pasta=?", (pasta,)).fetchone()[0]
    escanear(lib_id)
    return lib_id, None


def remover_biblioteca(lib_id):
    c = db()
    c.execute("DELETE FROM itens WHERE curso_id IN (SELECT id FROM cursos WHERE lib_id=?)", (lib_id,))
    c.execute("DELETE FROM aulas WHERE curso_id IN (SELECT id FROM cursos WHERE lib_id=?)", (lib_id,))
    c.execute("DELETE FROM cursos WHERE lib_id=?", (lib_id,))
    c.execute("DELETE FROM bibliotecas WHERE id=?", (lib_id,))
    c.commit()


def bibliotecas_online():
    """{id: a pasta existe agora?} - disco desconectado = False."""
    return {r["id"]: os.path.isdir(r["pasta"]) for r in db().execute("SELECT id, pasta FROM bibliotecas")}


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


# O visual fica no arquivo style.css, que deve estar na mesma pasta deste programa.

FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><style>.t{fill:#030407}.b{fill:none;stroke:#1558c9;stroke-opacity:.45;stroke-width:4}.k{fill:none;stroke:#1558c9;stroke-width:24}.a{fill:none;stroke:#d4ff24;stroke-width:24;stroke-linecap:round;stroke-dasharray:343.8 477.5}.p{fill:#d4ff24;stroke:#d4ff24;stroke-width:10;stroke-linejoin:round}@media (prefers-color-scheme:light){.t{fill:#d4ff24}.b{stroke:#030407;stroke-opacity:.14}.k{stroke:#030407;stroke-opacity:.16}.a{stroke:#1558c9}.p{fill:#030407;stroke:#030407}}</style><rect class="t" width="256" height="256" rx="64"/><rect class="b" x="2" y="2" width="252" height="252" rx="62"/><circle class="k" cx="128" cy="128" r="76"/><circle class="a" cx="128" cy="128" r="76" transform="rotate(-90 128 128)"/><polygon class="p" points="113,101 113,155 155,128"/></svg>"""

# ---------- banner do terminal (ASCII puro: funciona no cmd do Windows) ----------
# A = arco de progresso, T = trilho, P = play
BANNER_LOGO = [
    "      TTTTTAAAAAA",
    "    TTT         AAA",
    "   TT             AA",
    "  TT     PPP       AA",
    "  AA     PPPPPP    AA",
    "  AA     PPP       AA",
    "   AA             AA",
    "    AAA         AAA",
    "      AAAAAAAAAAA",
]
BANNER_TEXTO = [
    r" __  __          _                 _                      ",
    r"|  \/  |_   _   / \   ___ __ _  __| | ___ _ __ ___  _   _ ",
    r"| |\/| | | | | / _ \ / __/ _` |/ _` |/ _ \ '_ ` _ \| | | |",
    r"| |  | | |_| |/ ___ \ (_| (_| | (_| |  __/ | | | | | |_| |",
    r"|_|  |_|\__, /_/   \_\___\__,_|\__,_|\___|_| |_| |_|\__, |",
    r"        |___/                                       |___/ ",
]
BANNER_CORTE = [14, 14, 14, 14, 13, 13]


def _ativar_cores():
    """True se o terminal aceita cores ANSI (Windows 10+ precisa habilitar)."""
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name != "nt":
        return True
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        modo = ctypes.c_uint32()
        if not k.GetConsoleMode(h, ctypes.byref(modo)):
            return False
        return bool(k.SetConsoleMode(h, modo.value | 0x0004))
    except Exception:
        return False


def banner():
    import shutil
    cor = _ativar_cores()
    c = lambda n, t: ("\x1b[%sm%s\x1b[0m" % (n, t)) if cor and t.strip() else t
    arte = {"A": ("1;38;5;190", "@"), "T": ("38;5;26", "o"), "P": ("1;38;5;190", "#")}
    logo = []
    for ln in BANNER_LOGO:
        logo.append("".join(c(*arte[ch]) if ch in arte else " " for ch in ln.ljust(23)))
    texto = []
    for ln, corte in zip(BANNER_TEXTO, BANNER_CORTE):
        texto.append(c("1;97", ln[:corte]) + c("1;38;5;190", ln[corte:]))
    try:
        largura = shutil.get_terminal_size((100, 30)).columns
    except Exception:
        largura = 100
    sub = c("38;5;110", "Biblioteca de estudos offline")
    print()
    if largura >= 88:
        for i in range(9):
            t = texto[i - 1] if 1 <= i <= 6 else (sub if i == 8 else "")
            print("  " + logo[i] + "   " + t)
    else:
        for ln in logo:
            print("  " + ln)
        for ln in texto:
            print(" " + ln)
        print("  " + sub)
    print()


def pagina(titulo, corpo, extra=""):
    """Moldura comum de todas as páginas."""
    marca = '<a href="/" class="marca"><svg width="28" height="28" viewBox="0 0 256 256" aria-hidden="true"><circle cx="128" cy="128" r="76" fill="none" stroke="#1558c9" stroke-width="24"/><circle cx="128" cy="128" r="76" fill="none" stroke="#d4ff24" stroke-width="24" stroke-linecap="round" stroke-dasharray="343.8 477.5" transform="rotate(-90 128 128)"/><polygon points="113,101 113,155 155,128" fill="#d4ff24"/></svg><span>My<em>Academy</em></span></a>'
    menu = '<a href="/">Início</a>'
    menu += ' <a href="/notas">Anotações</a>'
    menu += ' <a href="/estudo">Estudo</a>'
    menu += ' <a href="/config">Configurações</a>'
    busca = '<form action="/busca" method="get"><input type="search" name="q" placeholder="Buscar cursos, aulas e anotações"> <button>Buscar</button></form>'
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)} - MyAcademy</title>
<link rel="stylesheet" href="/style.css">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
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


def barra(pct):
    return f'<progress value="{pct}" max="100"></progress> {pct:.0f}%'


def pagina_inicio():
    cursos = listar_cursos()
    corpo = "<h1>Seus cursos</h1>"
    meta_seg = int(config_get("meta_min", "30")) * 60
    hoje = estudo_por_dia().get(datetime.date.today().isoformat(), 0)
    corpo += f'<p>Hoje: {int(hoje // 60)} de {meta_seg // 60} min <progress value="{min(hoje, meta_seg)}" max="{meta_seg}"></progress></p>'
    c = continuar()
    if c:
        corpo += (f'<section class="continuar"><h2>Continuar de onde parou</h2>'
                  f'<p><a href="/aula/{c["id"]}">{esc(c["titulo"])}</a> <span class="mudo">({esc(c["curso"])})</span></p></section>')
    if not cursos:
        corpo += "<p>Nenhum curso encontrado. Confira a pasta informada.</p>"
    itens = ""
    for c in cursos:
        off = "" if bibliotecas_online().get(c["lib_id"], True) else ' <span class="aviso">disco desconectado</span>'
        extra = " " + barra(c["pct"])
        itens += f'<li class="cartao"><a href="/curso/{c["id"]}">{esc(c["nome"])}</a> <span class="mudo">{c["n"]} etapas</span>{extra}{off}</li>\n'
    return pagina("Início", corpo + f'<ul class="cursos">{itens}</ul>')


def linha_item(it):
    marca = ""
    marca = "✔ " if it["feito"] else ("▶ " if it["pos"] > 5 else "")
    titulo = f'<a href="/aula/{it["id"]}">{esc(it["titulo"])}</a>'
    return f'<li class="{"feito" if it.get("feito") else ""}">{marca}{titulo} <span class="mudo">{esc(it["tipo"])}</span></li>'


def pagina_curso(cid):
    cu = obter_curso(cid)
    if not cu:
        return None
    corpo = f'<p><a href="/">Início</a></p><h1>{esc(cu["nome"])}</h1>'
    todos = [i for a in cu["aulas"] for i in a["itens"]]
    fr = sum(1 if i["feito"] else (min(i["pos"] / i["dur"], 0.99) if i["dur"] else 0) for i in todos)
    corpo += f"<p>{barra(100 * fr / len(todos) if todos else 0)}</p>"
    # junta as aulas seguidas do mesmo módulo
    blocos = []
    for a in cu["aulas"]:
        if not blocos or blocos[-1][0] != a["grupo"]:
            blocos.append((a["grupo"], []))
        blocos[-1][1].append(a)
    for grupo, aulas in blocos:
        html_aulas = ""
        for a in aulas:
            html_aulas += f'<h3>{esc(a["nome"])}</h3><ol>' + "".join(linha_item(i) for i in a["itens"]) + "</ol>"
        if grupo:
            itens = [i for a in aulas for i in a["itens"]]
            feitos = sum(1 for i in itens if i["feito"])
            corpo += f'<details open><summary><strong>{esc(grupo)}</strong> <span class="mudo">{feitos}/{len(itens)} etapas</span></summary>{html_aulas}</details>'
        else:
            corpo += html_aulas
    return pagina(cu["nome"], corpo)


SCRIPT_PROGRESSO = """<script>
const ID = @ID@, INICIO = @POS@;
const v = document.querySelector('video');
const params = new URLSearchParams(location.search);
function salvar() {
  if (!v || !isFinite(v.duration)) return;
  fetch('/api/progresso', { method: 'POST', headers: { 'Content-Type': 'application/json' }, keepalive: true,
    body: JSON.stringify({ id: ID, pos: v.currentTime, dur: v.duration }) });
}
if (v) {
  v.addEventListener('loadedmetadata', () => {
    const t = parseFloat(params.get('t'));
    if (t >= 0) v.currentTime = t;                                          // veio de um link de anotação
    else if (INICIO > 5 && INICIO < v.duration - 5) v.currentTime = INICIO;   // retoma de onde parou
  });
  setInterval(() => { if (!v.paused) salvar(); }, 5000);
  v.addEventListener('pause', salvar);
  v.addEventListener('ended', salvar);
  window.addEventListener('pagehide', salvar);
}
</script>"""
SCRIPT_ESTUDO = """<script>
// conta os segundos em que você realmente estudou e avisa o servidor a cada 15 s
(function () {
  const v = document.querySelector('video');
  let acum = 0;
  function enviar() {
    if (acum < 1) return;
    const seg = Math.min(acum, 30); acum = 0;
    fetch('/api/estudo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, keepalive: true, body: JSON.stringify({ id: @ID@, seg: seg }) });
  }
  setInterval(() => { if (v ? !v.paused : !document.hidden) acum += 1; if (acum >= 15) enviar(); }, 1000);
  window.addEventListener('pagehide', enviar);
})();
</script>"""
SCRIPT_NOTA = """<script>
// ao anotar, guarda o instante exato do vídeo
document.getElementById('form-nota').addEventListener('submit', () => {
  const v = document.querySelector('video');
  document.getElementById('campo-t').value = v && isFinite(v.currentTime) ? v.currentTime : '';
});
</script>"""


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
    novo = "0" if it["feito"] else "1"
    rotulo = "Desmarcar como concluída" if it["feito"] else "Marcar como concluída"
    corpo += f'<form method="post" action="/aula/{iid}/feito"><input type="hidden" name="feito" value="{novo}"><button>{rotulo}</button></form>'
    scripts += SCRIPT_PROGRESSO.replace("@ID@", str(iid)).replace("@POS@", str(it["pos"]))
    corpo += '<section class="notas"><h2>Anotações</h2>'
    corpo += (f'<form id="form-nota" method="post" action="/notas/nova"><input type="hidden" name="id" value="{iid}">'
              '<input type="hidden" name="t" id="campo-t"><textarea name="texto" rows="3" cols="60" required placeholder="Escreva sua anotação..."></textarea><br>'
              '<button>Salvar anotação (no instante atual do vídeo)</button></form>')
    for n in notas_do_item(it["pid"]):
        quando = f'<a href="/aula/{iid}?t={int(n["t"])}">{mmss(n["t"])}</a> ' if n["t"] is not None else ""
        corpo += (f'<div class="nota">{quando}{esc(n["texto"])} '
                  f'<form method="post" action="/notas/remover" style="display:inline"><input type="hidden" name="id" value="{n["id"]}">'
                  f'<input type="hidden" name="volta" value="/aula/{iid}"><button>apagar</button></form></div>')
    corpo += "</section>"
    scripts += SCRIPT_NOTA
    scripts += SCRIPT_ESTUDO.replace("@ID@", str(iid))
    return pagina(it["titulo"], corpo, scripts)


def pagina_notas():
    corpo = "<h1>Suas anotações</h1>"
    linhas = db().execute("""SELECT n.*, i.id AS item_id, i.titulo, cu.nome AS curso FROM notas n
        JOIN (SELECT pid, MIN(id) AS id FROM itens GROUP BY pid) u ON u.pid=n.pid JOIN itens i ON i.id=u.id
        JOIN cursos cu ON cu.id=i.curso_id ORDER BY n.criado DESC""").fetchall()
    if not linhas:
        corpo += "<p>Você ainda não escreveu anotações. Abra uma aula e use o campo de anotações.</p>"
    for n in linhas:
        link = f'/aula/{n["item_id"]}' + (f'?t={int(n["t"])}' if n["t"] is not None else "")
        corpo += (f'<div class="nota"><a href="{link}">{esc(n["curso"])} / {esc(n["titulo"])}'
                  f'{" (" + mmss(n["t"]) + ")" if n["t"] is not None else ""}</a><br>{esc(n["texto"])}</div>')
    return pagina("Anotações", corpo)


def pagina_estudo():
    mapa = estudo_por_dia()
    meta_min = int(config_get("meta_min", "30"))
    hoje = datetime.date.today()
    seg_hoje = mapa.get(hoje.isoformat(), 0)
    corpo = "<h1>Tempo de estudo</h1>"
    corpo += f"<p>Hoje: <strong>{fmt_min(seg_hoje)}</strong> de {meta_min} min <progress value=\"{min(seg_hoje, meta_min * 60)}\" max=\"{meta_min * 60}\"></progress></p>"
    corpo += f"<p>Dias seguidos estudando: <strong>{sequencia(mapa)}</strong></p>"
    corpo += f"<p>Total estudado: <strong>{fmt_min(sum(mapa.values()))}</strong></p>"
    corpo += "<h2>Últimos 14 dias</h2><table><tr><th>Dia</th><th>Tempo</th><th>Meta</th></tr>"
    for k in range(14):
        d = hoje - datetime.timedelta(days=k)
        s = mapa.get(d.isoformat(), 0)
        corpo += f'<tr><td>{d.strftime("%d/%m")}</td><td>{fmt_min(s)}</td><td>{"✔" if s >= meta_min * 60 else ""}</td></tr>'
    corpo += "</table>"
    corpo += (f'<h2>Meta diária</h2><form method="post" action="/estudo/meta"><label>Minutos por dia: '
              f'<input type="number" name="meta_min" min="5" max="600" value="{meta_min}"></label> <button>Salvar</button></form>')
    return pagina("Estudo", corpo)


def pagina_busca(q):
    tokens = [t for t in re.findall(r"\w+", norm(q))]
    corpo = f"<h1>Busca</h1>"
    if not tokens:
        return pagina("Busca", corpo + "<p>Digite algo para buscar.</p>")
    def cond(coluna):
        return " AND ".join(f"{coluna} LIKE ?" for _ in tokens), tuple(f"%{t}%" for t in tokens)
    c = db()
    sql, par = cond("cu.nome_norm")
    cursos = c.execute(f"SELECT cu.id, cu.nome FROM cursos cu WHERE {sql} LIMIT 20", par).fetchall()
    sql, par = cond("i.titulo_norm")
    aulas = c.execute(f"SELECT i.id, i.titulo, cu.nome AS curso FROM itens i JOIN cursos cu ON cu.id=i.curso_id WHERE {sql} LIMIT 30", par).fetchall()
    sql, par = cond("i.conteudo_norm")
    textos = c.execute(f"SELECT i.id, i.titulo, cu.nome AS curso FROM itens i JOIN cursos cu ON cu.id=i.curso_id WHERE {sql} LIMIT 30", par).fetchall()
    sql, par = cond("n.texto_norm")
    notas = c.execute(f"""SELECT n.t, n.texto, i.id AS item_id, i.titulo FROM notas n JOIN (SELECT pid, MIN(id) AS id FROM itens GROUP BY pid) u ON u.pid=n.pid
        JOIN itens i ON i.id=u.id WHERE {sql} LIMIT 30""", par).fetchall()
    if not (cursos or aulas or textos or notas):
        corpo += f"<p>Nada encontrado para “{esc(q)}”.</p>"
    if cursos:
        corpo += "<h2>Cursos</h2><ul>" + "".join(f'<li><a href="/curso/{r["id"]}">{esc(r["nome"])}</a></li>' for r in cursos) + "</ul>"
    if aulas:
        corpo += "<h2>Aulas</h2><ul>" + "".join(f'<li><a href="/aula/{r["id"]}">{esc(r["titulo"])}</a> <span class="mudo">{esc(r["curso"])}</span></li>' for r in aulas) + "</ul>"
    if textos:
        corpo += "<h2>No texto ou na legenda</h2><ul>" + "".join(f'<li><a href="/aula/{r["id"]}">{esc(r["titulo"])}</a> <span class="mudo">{esc(r["curso"])}</span></li>' for r in textos) + "</ul>"
    if notas:
        corpo += "<h2>Anotações</h2><ul>" + "".join(
            f'<li><a href="/aula/{r["item_id"]}{"?t=" + str(int(r["t"])) if r["t"] is not None else ""}">{esc(r["titulo"])}</a>: {esc(r["texto"])}</li>' for r in notas) + "</ul>"
    return pagina("Busca: " + q, corpo)


def pagina_config(aviso=""):
    online = bibliotecas_online()
    corpo = "<h1>Configurações</h1>"
    if aviso:
        corpo += f'<p class="aviso">{esc(aviso)}</p>'
    corpo += "<h2>Pastas de cursos</h2>"
    refresh = '<meta http-equiv="refresh" content="2">' if ESTADO["ativo"] else ""
    if ESTADO["ativo"]:
        corpo += f'<p>⏳ {esc(ESTADO["msg"])}</p>'
    elif ESTADO["msg"].startswith("Erro"):
        corpo += f'<p class="aviso">{esc(ESTADO["msg"])}</p>'
    libs = db().execute("SELECT * FROM bibliotecas ORDER BY id").fetchall()
    if not libs:
        corpo += "<p>Nenhuma pasta cadastrada ainda.</p>"
    for b in libs:
        n = db().execute("SELECT COUNT(*) FROM cursos WHERE lib_id=?", (b["id"],)).fetchone()[0]
        modo = "esta pasta já é o curso" if b["modo"] == "curso" else "cada subpasta é um curso"
        estado = f"{n} cursos" if online.get(b["id"]) else "pasta não encontrada (disco desconectado?) - o progresso continua guardado"
        corpo += (f'<div class="cartao"><strong>{esc(b["nome"])}</strong><br><span class="mudo">{esc(b["pasta"])} - {modo} - {estado}</span><br>'
                  f'<form method="post" action="/config/atualizar" style="display:inline"><input type="hidden" name="id" value="{b["id"]}"><button>Atualizar</button></form> '
                  f'<form method="post" action="/config/remover" style="display:inline"><input type="hidden" name="id" value="{b["id"]}"><button>Remover</button></form></div>')
    corpo += ('<h2>Adicionar pasta</h2><form method="post" action="/config/adicionar">'
              '<p><label>Caminho: <input type="text" name="pasta" size="50" placeholder="Ex.: D:\\Cursos" required></label></p>'
              '<p><label>Nome (opcional): <input type="text" name="nome"></label></p>'
              '<p><label>Como ler esta pasta: <select name="modo"><option value="cursos">Cada subpasta é um curso</option>'
              '<option value="curso">Esta pasta já é o curso</option></select></label></p><button>Adicionar</button></form>')
    return pagina("Configurações", corpo, refresh)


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
            if partes[0] == "notas":
                return self.enviar(pagina_notas())
            if partes[0] == "estudo":
                return self.enviar(pagina_estudo())
            if partes[0] == "busca":
                return self.enviar(pagina_busca((qs.get("q") or [""])[0]))
            if partes[0] == "config":
                return self.enviar(pagina_config())
            if partes[0] == "style.css":
                with open(os.path.join(AQUI, "style.css"), "rb") as f:
                    return self.enviar(f.read(), "text/css; charset=utf-8")
            if partes[0] == "favicon.svg":
                return self.enviar(FAVICON_SVG, "image/svg+xml", extra={"Cache-Control": "public, max-age=3600"})
            self.nao_achei()
        except Exception as e:  # noqa
            self.enviar(pagina("Erro", f"<h1>Algo deu errado</h1><pre>{esc(type(e).__name__)}: {esc(e)}</pre>"), codigo=500)

    def corpo_form(self):
        tam = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(tam).decode("utf-8", errors="replace") if tam else ""
        if "json" in (self.headers.get("Content-Type") or ""):
            return json.loads(bruto or "{}")
        return {k: v[0] for k, v in parse_qs(bruto).items()}

    def do_POST(self):
        partes = [p for p in unquote(urlparse(self.path).path).split("/") if p]
        try:
            dados = self.corpo_form()
            if partes == ["api", "progresso"]:
                salvar_progresso(int(dados["id"]), dados.get("pos"), dados.get("dur"))
                return self.enviar("{}", "application/json")
            if len(partes) == 3 and partes[0] == "aula" and partes[2] == "feito":
                salvar_progresso(int(partes[1]), feito=dados.get("feito") == "1")
                return self.redirecionar(f"/aula/{partes[1]}")
            if partes == ["notas", "nova"]:
                it = obter_item(int(dados["id"]))
                texto = (dados.get("texto") or "").strip()[:5000]
                if it and texto:
                    t = float(dados["t"]) if dados.get("t") not in (None, "") else None
                    db().execute("INSERT INTO notas(pid,t,texto,texto_norm,criado) VALUES(?,?,?,?,?)",
                                 (it["pid"], t, texto, norm(texto), time.time()))
                    db().commit()
                return self.redirecionar(f"/aula/{dados['id']}")
            if partes == ["notas", "remover"]:
                db().execute("DELETE FROM notas WHERE id=?", (int(dados["id"]),))
                db().commit()
                volta = dados.get("volta") or "/notas"
                return self.redirecionar(volta if volta.startswith("/") and not volta.startswith("//") else "/notas")
            if partes == ["api", "estudo"]:
                it = obter_item(int(dados["id"]))
                seg = max(0.0, min(float(dados.get("seg") or 0), 30.0))
                if it and seg:
                    db().execute("""INSERT INTO estudo(dia,pid,seg) VALUES(?,?,?) ON CONFLICT(dia,pid) DO UPDATE SET seg=seg+excluded.seg""",
                                 (datetime.date.today().isoformat(), it["pid"], seg))
                    db().commit()
                return self.enviar("{}", "application/json")
            if partes == ["estudo", "meta"]:
                config_set("meta_min", max(5, min(int(dados.get("meta_min") or 30), 600)))
                return self.redirecionar("/estudo")
            if partes == ["config", "adicionar"]:
                lib_id, msg = adicionar_biblioteca(dados.get("pasta"), dados.get("nome"), dados.get("modo"))
                return self.enviar(pagina_config(msg or "Pasta adicionada. Lendo..."))
            if partes == ["config", "atualizar"]:
                escanear(int(dados["id"]))
                return self.redirecionar("/config")
            if partes == ["config", "remover"]:
                remover_biblioteca(int(dados["id"]))
                return self.redirecionar("/config")
            self.nao_achei()
        except Exception as e:  # noqa
            self.enviar(pagina("Erro", f"<h1>Algo deu errado</h1><pre>{esc(type(e).__name__)}: {esc(e)}</pre>"), codigo=500)


def main():
    ap = argparse.ArgumentParser(description="MyAcademy - biblioteca de estudos offline")
    ap.add_argument("--pasta", help="cadastra uma pasta de cursos ao iniciar (cada subpasta é um curso)")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--nao-abrir", action="store_true", help="não abre o navegador sozinho")
    a = ap.parse_args()

    iniciar_db()
    if a.pasta:
        _, msg = adicionar_biblioteca(a.pasta)
        if msg:
            print("Aviso:", msg)
    for b in db().execute("SELECT id FROM bibliotecas").fetchall():
        escanear(b["id"])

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
    banner()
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
