"""Descubridor de canales (userbot con Telethon).

Fases:
  1. buscar   -> busca en Telegram cada combinación término + sufijo.
  2. explorar -> en cada canal relevante revisa los últimos mensajes y anota
                 los canales de donde reenvían, los enlaces t.me/ y las @menciones.
  3. resolver -> averigua qué es cada @usuario anotado (canal, grupo, bot...).
  Las fases 2 y 3 se repiten hasta que no quede nada nuevo.

Uso:
  python descubrir.py                      # todo
  python descubrir.py --fases explorar,resolver
  python descubrir.py --rondas 3
  python descubrir.py --max-minutos 120   # se detiene solo a las 2 horas
  python descubrir.py --tema "neodata"    # agrega un tema nuevo y lo busca
  python descubrir.py --pedidos pedidos.json   # temas pedidos desde la app (GitHub Issues)
"""
import argparse
import asyncio
import json
import logging
import re
import time
import unicodedata

from telethon import TelegramClient, errors, functions, types
from telethon.sessions import StringSession

import config
import db

logging.basicConfig(format="%(asctime)s %(message)s", level=logging.INFO)
log = logging.getLogger("descubrir")

ENLACE_RE = re.compile(r"(?:t\.me|telegram\.me|telegram\.dog)/(?:s/)?([A-Za-z][A-Za-z0-9_]{3,31})\b", re.I)
MENCION_RE = re.compile(r"(?<![\w@/])@([A-Za-z][A-Za-z0-9_]{3,31})\b")
NO_SON_USUARIOS = {"joinchat", "addstickers", "addemoji", "share", "proxy", "socks",
                   "setlanguage", "addlist", "boost", "addtheme", "iv", "contact", "login"}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", (texto or "").lower())
    return "".join(ch for ch in texto if not unicodedata.combining(ch))


_PATRONES = []


def cargar_palabras():
    """Palabras clave = las de config.py + los temas pedidos desde la app."""
    global _PATRONES
    palabras = dict.fromkeys(normalizar(p) for p in config.PALABRAS_CLAVE + db.temas())
    _PATRONES = [re.compile(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])")
                 for p in palabras if p.strip()]


def relevancia(*textos):
    if not _PATRONES:
        cargar_palabras()
    t = normalizar(" ".join(x or "" for x in textos)).replace("_", " ")
    return sum(1 for p in _PATRONES if p.search(t))


def leer_pedidos(ruta):
    """Lee los Issues de GitHub cuyo título empieza con 'buscar:'."""
    temas = []
    for issue in json.load(open(ruta, encoding="utf-8")):
        titulo = issue.get("title", "")
        if titulo.lower().startswith("buscar:"):
            # Puede traer varios temas separados por comas: "buscar: trading, recetas, inglés"
            for parte in re.split(r"[,;]+", titulo[7:]):
                tema = " ".join(parte.split())[:60]
                if len(tema) >= 2:
                    temas.append(tema)
    return temas


LIMITE_DIARIO = int(getattr(config, "LIMITE_EXHAUSTIVAS_DIA", 3))   # temas nuevos por día


def agregar_temas(temas):
    """Pone en espera los temas pedidos y activa hasta LIMITE_DIARIO por día."""
    en_espera = [t for t in temas if db.agregar_tema(t)]
    if en_espera:
        log.info("Temas recibidos (en espera): %s", ", ".join(en_espera))
    activados = db.activar_temas(LIMITE_DIARIO)
    if activados:
        cargar_palabras()
        cambiados = db.recalcular_relevancia(relevancia)
        log.info("Temas activados hoy: %s (%d canales ya guardados ahora son relevantes)",
                 ", ".join(activados), cambiados)
    log.info("Cupo de hoy: %d de %d usados", db.usados_hoy(), LIMITE_DIARIO)


FIN = None   # momento en que hay que parar (si se usa --max-minutos)


class TiempoAgotado(Exception):
    pass


def revisar_tiempo(segundos_extra=0):
    if FIN is not None and time.monotonic() + segundos_extra > FIN:
        raise TiempoAgotado()


async def llamar(funcion, *args, **kwargs):
    """Ejecuta una llamada esperando lo que pida Telegram si hay FloodWait."""
    while True:
        try:
            return await funcion(*args, **kwargs)
        except errors.FloodWaitError as e:
            log.warning("FloodWait: Telegram pide esperar %s s", e.seconds)
            revisar_tiempo(e.seconds)
            await asyncio.sleep(e.seconds + 2)


def usuario_de(chat):
    if getattr(chat, "username", None):
        return chat.username
    for u in getattr(chat, "usernames", None) or []:
        if u.active:
            return u.username
    return None


async def guardar_chat(cliente, chat, origen, profundidad):
    """Guarda un canal/grupo público. Devuelve su relevancia o None si se ignoró."""
    if not isinstance(chat, types.Channel):
        return None
    usuario = usuario_de(chat)
    if not usuario or db.reciente(chat.id):
        return None
    try:
        completo = await llamar(cliente, functions.channels.GetFullChannelRequest(chat))
        info = completo.full_chat
        descripcion, miembros = info.about, info.participants_count
    except (errors.ChannelPrivateError, errors.ChannelInvalidError):
        return None
    rel = relevancia(chat.title, descripcion, usuario)
    db.guardar(chat.id, usuario, chat.title, descripcion, miembros,
               bool(chat.megagroup), rel, origen, profundidad)
    log.info("%s %-35s %7s miembros  rel=%d", "👥" if chat.megagroup else "📢",
             "@" + usuario, miembros or "?", rel)
    return rel


# --- Fase 1 ------------------------------------------------------------------

# Formas extra de buscar los temas pedidos desde la app (Telegram da pocos
# resultados por búsqueda, pero cada variante trae canales distintos).
SUFIJOS_EXTRA = ["vip", "oficial", "comunidad", "noticias", "academia", "pro", "tips", "premium",
                 "free", "group", "channel", "signals", "community", "news", "course", "academy",
                 "chat", "club", "world", "official"]
PREFIJOS = ["curso de", "grupo de", "canal de", "aprende", "club", "mundo", "comunidad", "todo"]
LETRAS = "abcdefghijklmnopqrstuvwxyz0123456789"


def variantes_tema(t):
    una_palabra = " " not in t.strip()
    yield from (f"{t} {s}".strip() for s in list(config.SUFIJOS) + SUFIJOS_EXTRA)
    yield from (f"{p} {t}" for p in PREFIJOS)
    # Truco: "tradinga", "tradingb"... encuentra canales cuyo @usuario empieza así
    yield from ((t.replace(" ", "") + l) if una_palabra else f"{t} {l}" for l in LETRAS)
    if una_palabra:
        yield from (f"{t}_{l}" for l in LETRAS[:26])


async def fase_buscar(cliente):
    # Primero los temas pedidos más recientes (con todas las variantes), luego los de config.py
    todas = []
    for t in reversed(db.temas()):
        todas += list(variantes_tema(t))
    todas += [f"{t} {s}".strip() for t in config.TERMINOS for s in config.SUFIJOS]
    consultas = [q for q in dict.fromkeys(todas) if not db.busqueda_hecha(q)]
    log.info("Fase 1: %d búsquedas nuevas", len(consultas))
    for i, q in enumerate(consultas, 1):
        revisar_tiempo()
        resultado = await llamar(cliente, functions.contacts.SearchRequest(q=q, limit=100))
        log.info("[%d/%d] '%s' -> %d chats", i, len(consultas), q, len(resultado.chats))
        for chat in resultado.chats:
            await guardar_chat(cliente, chat, f"búsqueda: {q}", 0)
        db.marcar_busqueda(q)
        await asyncio.sleep(config.PAUSA_BUSQUEDA)


# --- Fase 2 ------------------------------------------------------------------

def usuarios_en_mensaje(m):
    textos = [m.message or ""]
    for ent in m.entities or []:
        if isinstance(ent, types.MessageEntityTextUrl):
            textos.append(ent.url)
    if isinstance(m.reply_markup, types.ReplyInlineMarkup):
        for fila in m.reply_markup.rows:
            textos += [b.url for b in fila.buttons if getattr(b, "url", None)]
    texto = "\n".join(textos)
    encontrados = set(ENLACE_RE.findall(texto)) | set(MENCION_RE.findall(m.message or ""))
    return {u for u in encontrados if u.lower() not in NO_SON_USUARIOS and not u.lower().endswith("bot")}


async def explorar_canal(cliente, fila):
    origen, prof = fila["username"], fila["profundidad"] + 1
    reenviados, usuarios = 0, set()
    try:
        async for m in cliente.iter_messages(fila["username"], limit=config.MENSAJES_POR_CANAL):
            if m.fwd_from and isinstance(m.fwd_from.from_id, types.PeerChannel) and m.forward:
                chat = m.forward.chat
                if chat is not None and await guardar_chat(cliente, chat, origen, prof) is not None:
                    reenviados += 1
            usuarios |= usuarios_en_mensaje(m)
    except (errors.ChannelPrivateError, errors.UsernameNotOccupiedError, ValueError) as e:
        log.info("No se pudo leer @%s (%s)", fila["username"], type(e).__name__)
    for u in usuarios:
        db.agregar_pendiente(u, prof, origen)
    db.commit()
    db.marcar_explorado(fila["id"])
    log.info("Explorado @%s: %d canales por reenvíos, %d @usuarios anotados",
             fila["username"], reenviados, len(usuarios))


async def fase_explorar(cliente):
    total = 0
    while lote := db.por_explorar():
        for fila in lote:
            revisar_tiempo()
            await explorar_canal(cliente, fila)
            total += 1
            await asyncio.sleep(config.PAUSA_EXPLORAR)
    log.info("Fase 2: %d canales explorados", total)
    return total


# --- Fase 3 ------------------------------------------------------------------

async def fase_resolver(cliente):
    lote = db.pendientes(config.RESOLVER_POR_RONDA)
    log.info("Fase 3: resolviendo %d @usuarios", len(lote))
    nuevos = 0
    for fila in lote:
        revisar_tiempo()
        u = fila["username"]
        try:
            entidad = await llamar(cliente.get_entity, u)
        except (ValueError, errors.UsernameInvalidError, errors.UsernameNotOccupiedError):
            db.descartar(u)
            continue
        if await guardar_chat(cliente, entidad, fila["origen"], fila["profundidad"]) is None:
            db.descartar(u)          # era una persona, un bot o un canal sin acceso
        else:
            nuevos += 1
        await asyncio.sleep(config.PAUSA_RESOLVER)
    return nuevos


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fases", default="buscar,explorar,resolver")
    ap.add_argument("--rondas", type=int, default=5, help="rondas de explorar+resolver")
    ap.add_argument("--max-minutos", type=float, default=0, help="parar solo después de N minutos")
    ap.add_argument("--tema", action="append", default=[], help="tema nuevo a buscar (se puede repetir)")
    ap.add_argument("--pedidos", help="archivo JSON con los Issues de GitHub")
    args = ap.parse_args()
    temas = args.tema + (leer_pedidos(args.pedidos) if args.pedidos else [])
    agregar_temas(temas)
    cargar_palabras()
    fases = set(args.fases.split(","))
    global FIN
    if args.max_minutos:
        FIN = time.monotonic() + args.max_minutos * 60

    sesion = StringSession(config.SESION_STRING) if config.SESION_STRING else config.SESION
    cliente = TelegramClient(sesion, config.API_ID, config.API_HASH, flood_sleep_threshold=120)
    await cliente.connect()
    if not await cliente.is_user_authorized():
        if config.SESION_STRING:
            raise SystemExit("La SESION_STRING no es válida o caducó. Genera otra con generar_sesion.py")
        await cliente.start()   # la primera vez pide tu teléfono y el código
    try:
        if "buscar" in fases:
            await fase_buscar(cliente)
        for ronda in range(1, args.rondas + 1):
            log.info("===== Ronda %d =====", ronda)
            explorados = await fase_explorar(cliente) if "explorar" in fases else 0
            nuevos = await fase_resolver(cliente) if "resolver" in fases else 0
            if not explorados and not nuevos:
                break
    except TiempoAgotado:
        log.info("Se acabó el tiempo; se continúa en la próxima ejecución.")
    finally:
        log.info("Resumen: %s", db.estadisticas())
        db.cerrar()
        await cliente.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
