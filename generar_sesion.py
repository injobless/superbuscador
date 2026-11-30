"""Genera tu SESION_STRING (se hace UNA sola vez).

Ejecútalo en GitHub Codespaces o en tu computadora:
    pip install telethon
    python generar_sesion.py

Te pedirá tu API_ID, API_HASH, tu número y el código que Telegram te envíe.
Al final imprime un texto largo: cópialo en GitHub como secreto SESION_STRING.
¡No se lo des a nadie! Quien lo tenga puede entrar a esa cuenta de Telegram.
"""
from telethon.sessions import StringSession
from telethon.sync import TelegramClient

api_id = int(input("API_ID: ").strip())
api_hash = input("API_HASH: ").strip()

with TelegramClient(StringSession(), api_id, api_hash) as cliente:
    texto = cliente.session.save()

print("\n=== Copia TODO el texto de abajo y guárdalo como secreto SESION_STRING ===\n")
print(texto)
print("\n===========================================================================")
