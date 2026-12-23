"""Base de datos SQLite con búsqueda de texto completo (FTS5)."""
import math
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone

import config

ESQUEMA = """
PRAGMA journal_mode=WAL;

CREATE TABLE IF NOT EXISTS canales(
    id          INTEGER PRIMARY KEY,      -- id de Telegram
    username    TEXT UNIQUE COLLATE NOCASE,
    titulo      TEXT,
    descripcion TEXT,
    miembros    INTEGER DEFAULT 0,
    es_grupo    INTEGER DEFAULT 0,
    relevancia  REAL DEFAULT 0,
    origen      TEXT,                     -- búsqueda o canal donde se encontró
    profundidad INTEGER DEFAULT 0,
    explorado   INTEGER DEFAULT 0,
    actualizado REAL
);

CREATE VIRTUAL TABLE IF NOT EXISTS canales_fts USING fts5(
    username, titulo, descripcion,
    content='canales', content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE TRIGGER IF NOT EXISTS canales_ai AFTER INSERT ON canales BEGIN
    INSERT INTO canales_fts(rowid, username, titulo, descripcion)
    VALUES (new.id, new.username, new.titulo, new.descripcion);
END;
CREATE TRIGGER IF NOT EXISTS canales_ad AFTER DELETE ON canales BEGIN
    INSERT INTO canales_fts(canales_fts, rowid, username, titulo, descripcion)
    VALUES ('delete', old.id, old.username, old.titulo, old.descripcion);
END;
CREATE TRIGGER IF NOT EXISTS canales_au AFTER UPDATE ON canales BEGIN
    INSERT INTO canales_fts(canales_fts, rowid, username, titulo, descripcion)
    VALUES ('delete', old.id, old.username, old.titulo, old.descripcion);
    INSERT INTO canales_fts(rowid, username, titulo, descripcion)
    VALUES (new.id, new.username, new.titulo, new.descripcion);
END;

-- @usuarios vistos en enlaces/menciones que aún no sabemos qué son
CREATE TABLE IF NOT EXISTS pendientes(
    username    TEXT PRIMARY KEY COLLATE NOCASE,
    profundidad INTEGER,
    origen      TEXT,
    menciones   INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS descartados(username TEXT PRIMARY KEY COLLATE NOCASE);
CREATE TABLE IF NOT EXISTS busquedas(q TEXT PRIMARY KEY, fecha REAL);
-- temas pedidos desde la app (se suman a config.TERMINOS y PALABRAS_CLAVE)
CREATE TABLE IF NOT EXISTS temas(tema TEXT PRIMARY KEY COLLATE NOCASE, fecha REAL);
"""

_con = None


def con():
    global _con
    if _con is None:
        _con = sqlite3.connect(config.DB_PATH, timeout=30)
        _con.row_factory = sqlite3.Row
        _con.executescript(ESQUEMA)
        _migrar(_con)
    return _con


def _migrar(c):
    """Agrega columnas nuevas a bases creadas con versiones anteriores."""
    columnas = {f[1] for f in c.execute("PRAGMA table_info(temas)")}
    if "estado" not in columnas:
        c.execute("ALTER TABLE temas ADD COLUMN estado TEXT DEFAULT 'activo'")
    if "activado" not in columnas:
        c.execute("ALTER TABLE temas ADD COLUMN activado REAL")
        c.execute("UPDATE temas SET activado=fecha WHERE estado='activo'")
    c.commit()


# --- Escritura ---------------------------------------------------------------

def reciente(canal_id):
    fila = con().execute("SELECT actualizado FROM canales WHERE id=?", (canal_id,)).fetchone()
    return bool(fila and fila["actualizado"] and
                time.time() - fila["actualizado"] < config.DIAS_ACTUALIZAR * 86400)


def guardar(id, username, titulo, descripcion, miembros, es_grupo, relevancia, origen, profundidad):
    c = con()
    try:
        c.execute("""
            INSERT INTO canales(id, username, titulo, descripcion, miembros, es_grupo,
                                relevancia, origen, profundidad, actualizado)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
                username=excluded.username, titulo=excluded.titulo,
                descripcion=excluded.descripcion, miembros=excluded.miembros,
                es_grupo=excluded.es_grupo, relevancia=excluded.relevancia,
                profundidad=min(profundidad, excluded.profundidad),
                actualizado=excluded.actualizado
        """, (id, username, titulo, descripcion, miembros or 0, int(es_grupo),
              relevancia, origen, profundidad, time.time()))
    except sqlite3.IntegrityError:
        # El @usuario pasó a otro canal: liberamos el viejo y reintentamos.
        c.execute("UPDATE canales SET username=NULL WHERE username=? AND id<>?", (username, id))
        return guardar(id, username, titulo, descripcion, miembros, es_grupo,
                       relevancia, origen, profundidad)
    c.execute("DELETE FROM pendientes WHERE username=?", (username,))
    c.commit()


def conocido(username):
    c = con()
    return bool(
        c.execute("SELECT 1 FROM canales WHERE username=?", (username,)).fetchone()
        or c.execute("SELECT 1 FROM descartados WHERE username=?", (username,)).fetchone()
    )


def agregar_pendiente(username, profundidad, origen):
    if conocido(username):
        return
    con().execute("""
        INSERT INTO pendientes(username, profundidad, origen) VALUES (?,?,?)
        ON CONFLICT(username) DO UPDATE SET
            menciones=menciones+1,
            profundidad=min(profundidad, excluded.profundidad)
    """, (username, profundidad, origen))


def descartar(username):
    c = con()
    c.execute("INSERT OR IGNORE INTO descartados VALUES (?)", (username,))
    c.execute("DELETE FROM pendientes WHERE username=?", (username,))
    c.commit()


def pendientes(n):
    return con().execute(
        "SELECT * FROM pendientes ORDER BY menciones DESC, profundidad LIMIT ?", (n,)
    ).fetchall()


def por_explorar(n=50):
    return con().execute("""
        SELECT * FROM canales
        WHERE explorado=0 AND relevancia>=? AND profundidad<? AND username IS NOT NULL
        ORDER BY relevancia DESC, miembros DESC LIMIT ?
    """, (config.RELEVANCIA_MIN, config.PROFUNDIDAD_MAX, n)).fetchall()


def marcar_explorado(canal_id):
    c = con()
    c.execute("UPDATE canales SET explorado=1 WHERE id=?", (canal_id,))
    c.commit()


def commit():
    con().commit()


def busqueda_hecha(q):
    return bool(con().execute("SELECT 1 FROM busquedas WHERE q=?", (q,)).fetchone())


def marcar_busqueda(q):
    c = con()
    c.execute("INSERT OR REPLACE INTO busquedas VALUES (?,?)", (q, time.time()))
    c.commit()


# --- Temas pedidos desde la app: cola con límite de temas nuevos por día ---
MEXICO = timezone(timedelta(hours=-6))   # hora del centro de México (sin horario de verano)


def inicio_de_hoy():
    ahora = datetime.now(MEXICO)
    return ahora.replace(hour=0, minute=0, second=0, microsecond=0)


def agregar_tema(tema):
    """Guarda un tema pedido EN ESPERA. Devuelve True si es nuevo."""
    c = con()
    cur = c.execute("INSERT OR IGNORE INTO temas(tema, fecha, estado) VALUES (?,?, 'espera')",
                    (tema, time.time()))
    c.commit()
    return cur.rowcount == 1


def usados_hoy():
    return con().execute("SELECT count(*) FROM temas WHERE activado >= ?",
                         (inicio_de_hoy().timestamp(),)).fetchone()[0]


def activar_temas(limite):
    """Activa los temas en espera más antiguos, sin pasar de `limite` por día."""
    c = con()
    libres = max(0, limite - usados_hoy())
    filas = c.execute("SELECT tema FROM temas WHERE estado='espera' ORDER BY fecha LIMIT ?",
                      (libres,)).fetchall()
    ahora = time.time()
    for f in filas:
        c.execute("UPDATE temas SET estado='activo', activado=? WHERE tema=?", (ahora, f["tema"]))
    c.commit()
    return [f["tema"] for f in filas]


def temas():
    """Temas activos (los que se buscan)."""
    return [f["tema"] for f in con().execute(
        "SELECT tema FROM temas WHERE estado='activo' ORDER BY activado, fecha")]


def todos_los_temas():
    return con().execute(
        "SELECT tema, estado, fecha, activado FROM temas ORDER BY estado='espera', fecha").fetchall()


def recalcular_relevancia(funcion):
    """Vuelve a calificar todos los canales guardados (cuando hay temas nuevos)."""
    c = con()
    filas = c.execute("SELECT id, username, titulo, descripcion, relevancia FROM canales").fetchall()
    cambios = [(r, f["id"]) for f in filas
               if (r := funcion(f["titulo"], f["descripcion"], f["username"])) != f["relevancia"]]
    c.executemany("UPDATE canales SET relevancia=? WHERE id=?", cambios)
    c.commit()
    return len(cambios)


def cerrar():
    """Vuelca todo al archivo .db (para poder subirlo a GitHub) y cierra."""
    global _con
    if _con is not None:
        _con.commit()
        _con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        _con.close()
        _con = None


# --- Búsqueda ----------------------------------------------------------------

def _consulta_fts(texto, operador):
    palabras = [p for p in re.findall(r"\w+", texto.lower()) if len(p) > 1][:8]
    return f" {operador} ".join(f'"{p}"*' for p in palabras)


def buscar(texto, limite=10, desde=0, solo_relevantes=False):
    """Devuelve (total, filas). Primero exige todas las palabras; si no hay
    resultados, acepta cualquiera. Ordena por coincidencia y popularidad."""
    filtro = "AND c.relevancia>0" if solo_relevantes else ""
    for operador in ("AND", "OR"):
        q = _consulta_fts(texto, operador)
        if not q:
            return 0, []
        filas = con().execute(f"""
            SELECT c.*, bm25(canales_fts, 3.0, 5.0, 1.0) AS bm
            FROM canales_fts JOIN canales c ON c.id = canales_fts.rowid
            WHERE canales_fts MATCH ? AND c.username IS NOT NULL {filtro}
            LIMIT 2000
        """, (q,)).fetchall()
        if filas:
            break
    # bm25 es negativo (más negativo = mejor). Sumamos un bono por miembros.
    filas = sorted(filas, key=lambda f: -f["bm"] + 0.6 * math.log10((f["miembros"] or 0) + 10),
                   reverse=True)
    return len(filas), filas[desde:desde + limite]


def estadisticas():
    c = con()
    q = lambda sql: c.execute(sql).fetchone()[0]
    return {
        "canales": q("SELECT count(*) FROM canales WHERE es_grupo=0"),
        "grupos": q("SELECT count(*) FROM canales WHERE es_grupo=1"),
        "relevantes": q("SELECT count(*) FROM canales WHERE relevancia>0"),
        "explorados": q("SELECT count(*) FROM canales WHERE explorado=1"),
        "pendientes": q("SELECT count(*) FROM pendientes"),
    }
