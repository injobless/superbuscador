"""Exporta todos los canales encontrados a docs/canales.json para la app del celular.

Uso: python exportar.py
"""
import json
import time
from datetime import datetime, timedelta
from pathlib import Path

import db

SALIDA = Path(__file__).parent / "docs" / "canales.json"
ESTADO = Path(__file__).parent / "docs" / "estado.json"
HORAS_DE_BUSQUEDA = [(3, 17), (9, 17), (15, 17)]   # hora de México (igual que el workflow)


def proxima_busqueda(ahora):
    for dias in (0, 1):
        for h, m in HORAS_DE_BUSQUEDA:
            t = (ahora + timedelta(days=dias)).replace(hour=h, minute=m, second=0, microsecond=0)
            if t > ahora:
                return t
    return ahora


def exportar_estado():
    """Estado de las búsquedas exhaustivas para la pestaña 'Mis búsquedas' de la app."""
    import descubrir
    limite = descubrir.LIMITE_DIARIO
    hoy = db.inicio_de_hoy()
    usados = db.usados_hoy()
    libres_hoy = max(0, limite - usados)
    fecha = lambda ts: datetime.fromtimestamp(ts, db.MEXICO).strftime("%Y-%m-%d %H:%M") if ts else None
    temas, i = [], 0
    for f in db.todos_los_temas():
        t = {"tema": f["tema"], "estado": f["estado"], "pedido": fecha(f["fecha"]), "activado": fecha(f["activado"])}
        if f["estado"] == "espera":
            dia = 0 if i < libres_hoy else 1 + (i - libres_hoy) // limite
            t["inicio"] = (hoy + timedelta(days=dia)).strftime("%Y-%m-%d")
            i += 1
        temas.append(t)
    ahora = datetime.now(db.MEXICO)
    datos = {
        "actualizado": ahora.strftime("%Y-%m-%d %H:%M"),
        "hoy": hoy.strftime("%Y-%m-%d"),
        "limite": limite,
        "usados_hoy": usados,
        "proxima_busqueda": proxima_busqueda(ahora).strftime("%Y-%m-%d %H:%M"),
        "temas": temas,
    }
    ESTADO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Estado: {usados}/{limite} usados hoy, {i} temas en espera")


def main():
    filas = db.con().execute("""
        SELECT username, titulo, descripcion, miembros, es_grupo FROM canales
        WHERE username IS NOT NULL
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
    exportar_estado()


if __name__ == "__main__":
    main()
