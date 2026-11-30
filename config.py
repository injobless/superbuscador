"""Configuración del superbuscador de canales.

Las claves secretas van en el archivo .env (copia .env.example).
Las listas de palabras de abajo sí puedes editarlas aquí libremente.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# --- Credenciales (desde .env) ---------------------------------------------
API_ID = int(os.environ.get("API_ID", "0"))          # de https://my.telegram.org
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")          # de @BotFather
SESION = os.environ.get("SESION", "descubridor")     # nombre del archivo .session
SESION_STRING = os.environ.get("SESION_STRING", "")  # sesión en texto (para GitHub Actions)
DB_PATH = os.environ.get("DB_PATH", "canales.db")

# --- Qué buscar --------------------------------------------------------------
# Términos base. Cada uno se combina con cada sufijo, así que
# 9 términos x 15 sufijos = 135 búsquedas distintas en Telegram.
TERMINOS = [
    "autocad", "auto cad", "civil 3d", "revit", "dwg",
    "planos autocad", "bloques autocad", "dibujo tecnico", "cad cam",
]
SUFIJOS = [
    "", "español", "curso", "cursos", "gratis", "tutoriales", "pdf",
    "libros", "ingenieria", "arquitectura", "mexico", "latam",
    "grupo", "canal", "2026",
]

# Palabras que hacen "relevante" a un canal (se buscan como palabra completa
# en título, descripción y usuario, sin importar acentos ni mayúsculas).
# Solo se exploran los canales relevantes, para no recorrer todo Telegram.
PALABRAS_CLAVE = [
    "autocad", "auto cad", "civil 3d", "civil3d", "revit", "dwg", "cad",
    "planos", "bloques", "archicad", "sketchup", "dibujo tecnico",
    "autodesk", "bim", "inventor", "solidworks", "topografia",
]

# --- Ritmo y límites (para no ser bloqueado) -------------------------------
PAUSA_BUSQUEDA = 3        # segundos entre búsquedas
PAUSA_EXPLORAR = 2        # segundos entre canales explorados
PAUSA_RESOLVER = 8        # segundos entre @usuarios resueltos (Telegram es estricto aquí)
RESOLVER_POR_RONDA = 150  # máx. @usuarios a resolver por ronda (~200/día es lo seguro)
MENSAJES_POR_CANAL = 300  # mensajes recientes a revisar en cada canal
PROFUNDIDAD_MAX = 3       # saltos máximos desde los resultados de búsqueda
RELEVANCIA_MIN = 1        # coincidencias mínimas para explorar un canal
DIAS_ACTUALIZAR = 7       # no volver a pedir datos de un canal antes de N días
