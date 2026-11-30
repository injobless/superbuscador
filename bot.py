"""Bot de búsqueda (aiogram 3). Consulta la base que llena descubrir.py.

Uso: python bot.py
"""
import asyncio
import hashlib
import html
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import (CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup,
                           LinkPreviewOptions, Message)

import config
import db

POR_PAGINA = 10
dp = Dispatcher()
_consultas = {}   # clave corta -> texto buscado (para los botones de página)


def clave(texto):
    k = hashlib.sha1(texto.encode()).hexdigest()[:12]
    _consultas[k] = texto
    return k


def miembros(n):
    n = n or 0
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}k"
    return str(n)


def pagina_resultados(texto, pagina):
    total, filas = db.buscar(texto, POR_PAGINA, pagina * POR_PAGINA)
    if not total:
        return (f"No encontré canales para <b>{html.escape(texto)}</b>.\n"
                "Prueba con menos palabras o sinónimos (ej. <i>revit</i>, <i>planos</i>)."), None
    paginas = (total - 1) // POR_PAGINA + 1
    lineas = [f"🔎 <b>{html.escape(texto)}</b> — {total} resultados · página {pagina + 1}/{paginas}\n"]
    for i, c in enumerate(filas, start=pagina * POR_PAGINA + 1):
        icono = "👥" if c["es_grupo"] else "📢"
        titulo = html.escape(c["titulo"] or c["username"])
        lineas.append(f'{i}. {icono} <a href="https://t.me/{c["username"]}">{titulo}</a>'
                      f' · {miembros(c["miembros"])}')
        desc = " ".join((c["descripcion"] or "").split())
        if desc:
            lineas.append(f"    <i>{html.escape(desc[:110] + ('…' if len(desc) > 110 else ''))}</i>")
    k, botones = clave(texto), []
    if pagina > 0:
        botones.append(InlineKeyboardButton(text="◀️ Anterior", callback_data=f"p:{k}:{pagina - 1}"))
    if pagina + 1 < paginas:
        botones.append(InlineKeyboardButton(text="Siguiente ▶️", callback_data=f"p:{k}:{pagina + 1}"))
    teclado = InlineKeyboardMarkup(inline_keyboard=[botones]) if botones else None
    return "\n".join(lineas), teclado


@dp.message(CommandStart())
async def inicio(m: Message):
    await m.answer("👋 Escríbeme lo que buscas y te doy canales y grupos de Telegram.\n"
                   "Ejemplo: <code>autocad español</code>\n\n/stats — tamaño del índice")


@dp.message(Command("stats"))
async def stats(m: Message):
    s = db.estadisticas()
    await m.answer(f"📢 Canales: {s['canales']}\n👥 Grupos: {s['grupos']}\n"
                   f"🎯 Relevantes: {s['relevantes']}\n🔍 Explorados: {s['explorados']}\n"
                   f"⏳ Por revisar: {s['pendientes']}")


async def responder_busqueda(m: Message, texto: str):
    cuerpo, teclado = pagina_resultados(texto.strip(), 0)
    await m.answer(cuerpo, reply_markup=teclado)


@dp.message(Command("buscar"))
async def cmd_buscar(m: Message, command: CommandObject):
    if not command.args:
        return await m.answer("Escribe algo después de /buscar, ej. <code>/buscar civil 3d</code>")
    await responder_busqueda(m, command.args)


@dp.message(F.text & ~F.text.startswith("/"))
async def texto_libre(m: Message):
    await responder_busqueda(m, m.text)


@dp.callback_query(F.data.startswith("p:"))
async def cambiar_pagina(cb: CallbackQuery):
    _, k, pagina = cb.data.split(":")
    texto = _consultas.get(k)
    if texto is None:
        return await cb.answer("Esta búsqueda expiró, vuelve a escribirla.", show_alert=True)
    cuerpo, teclado = pagina_resultados(texto, int(pagina))
    await cb.message.edit_text(cuerpo, reply_markup=teclado)
    await cb.answer()


async def main():
    logging.basicConfig(level=logging.INFO)
    bot = Bot(config.BOT_TOKEN, default=DefaultBotProperties(
        parse_mode="HTML", link_preview=LinkPreviewOptions(is_disabled=True)))
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
