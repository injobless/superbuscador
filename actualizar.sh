#!/bin/sh
# Busca canales nuevos, exporta la lista y la sube a GitHub (la app se actualiza sola).
# Uso: sh actualizar.sh
set -e
python descubrir.py --fases explorar,resolver --rondas 3
python exportar.py
git add docs/canales.json
git commit -m "Actualizar canales $(date +%Y-%m-%d)" || echo "Sin cambios"
git push
