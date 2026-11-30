"""Exporta los canales relevantes a docs/canales.json para la app del celular.

Uso: python exportar.py
"""
import json
import time
from pathlib import Path

import db

SALIDA = Path(__file__).parent / "docs" / "canales.json"


def main():
    filas = db.con().execute("""
        SELECT username, titulo, descripcion, miembros, es_grupo FROM canales
        WHERE relevancia > 0 AND username IS NOT NULL
        ORDER BY miembros DESC
    """).fetchall()
    canales = [{
        "u": f["username"],
        "t": f["titulo"] or f["username"],
        "d": " ".join((f["descripcion"] or "").split())[:300],
        "m": f["miembros"] or 0,
        "g": f["es_grupo"],
    } for f in filas]
    datos = {"actualizado": time.strftime("%Y-%m-%d %H:%M"), "canales": canales}
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(canales)} canales exportados a {SALIDA} ({SALIDA.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
