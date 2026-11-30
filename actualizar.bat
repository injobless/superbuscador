@echo off
REM Busca canales nuevos, exporta la lista y la sube a GitHub (la app se actualiza sola).
python descubrir.py --fases explorar,resolver --rondas 3
python exportar.py
git add docs/canales.json
git commit -m "Actualizar canales"
git push
pause
