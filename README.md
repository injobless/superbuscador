# Superbuscador de canales de Telegram

> 👉 **¿Quieres lo más fácil y gratis?** Sigue **[PASOS.md](PASOS.md)**: GitHub
> busca canales todos los días por ti y publica la app de tu celular.
> Lo de abajo es para quien prefiere correrlo en su propia computadora.

Encuentra muchos más canales y grupos de un tema (ej. AutoCAD) que la búsqueda
normal de Telegram, y los pone a tu disposición en un bot.

## Cómo encuentra más canales

1. **Muchas búsquedas**: combina cada término con cada sufijo
   (`autocad`, `autocad español`, `autocad cursos`, `revit pdf`...). Cada búsqueda
   de Telegram da pocos resultados, pero 135 búsquedas distintas dan muchos más.
2. **Bola de nieve**: en cada canal relevante revisa los últimos 300 mensajes y
   anota los canales de donde **reenvían**, los enlaces **t.me/** y las **@menciones**.
   Los canales de un tema se recomiendan y reenvían entre ellos todo el tiempo.
3. Repite el paso 2 con los canales nuevos (hasta 3 saltos), y solo con los que
   hablen del tema, para no acabar recorriendo todo Telegram.

## Instalación

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # y rellénalo
```

- `API_ID` y `API_HASH`: entra a https://my.telegram.org → *API development tools*.
- `BOT_TOKEN`: habla con @BotFather → `/newbot`.

> Usa una **cuenta secundaria** de Telegram para el descubridor, no tu número
> personal: si haces muchas consultas, Telegram puede limitarla.

## Uso

```bash
# 1. Llenar la base (la primera vez pide teléfono y código de la cuenta)
python descubrir.py

# 2. Arrancar el bot (en otra terminal, puede correr al mismo tiempo)
python bot.py
```

En el bot escribe `autocad español`, `civil 3d`, `bloques dwg`... y usa `/stats`
para ver cuántos canales llevas.

Para seguir creciendo el índice otro día (sin repetir las búsquedas):

```bash
python descubrir.py --fases explorar,resolver --rondas 3
```

## Cambiar de tema

Todo está en `config.py`:

- `TERMINOS` y `SUFIJOS`: qué se busca en Telegram.
- `PALABRAS_CLAVE`: qué hace "relevante" a un canal (solo esos se exploran y se
  muestran en el bot).

## Límites de Telegram (importante)

- **Resolver @usuarios** está muy limitado (~200 al día por cuenta). Por eso la
  fase 3 resuelve 150 por ronda y prioriza los más mencionados. Si aparece
  `FloodWait`, el programa espera solo lo que Telegram pida.
- Los **reenvíos** no gastan ese límite, así que son la fuente más rápida de canales.
- Solo se indexan canales y grupos **públicos** (con @usuario). Los enlaces de
  invitación privados (`t.me/+...`) se ignoran.

## App para el celular (gratis)

La carpeta `docs/` es una app web instalable. La búsqueda se hace dentro del
celular, así que no necesitas pagar ningún servidor: solo GitHub Pages (gratis).

### Publicarla (una sola vez)

1. Crea una cuenta en https://github.com y un repositorio nuevo **público**
   llamado, por ejemplo, `superbuscador`.
2. Instala Git (https://git-scm.com) y, dentro de la carpeta del proyecto:
   ```bash
   python exportar.py
   git init
   git add .
   git commit -m "Primera versión"
   git branch -M main
   git remote add origin https://github.com/TU_USUARIO/superbuscador.git
   git push -u origin main
   ```
   El archivo `.gitignore` evita que se suban `.env`, `*.session` y la base de
   datos. **Nunca subas esos archivos**: dan acceso a tu cuenta de Telegram.
3. En GitHub: *Settings → Pages → Build and deployment*: elige
   **Deploy from a branch**, rama `main`, carpeta `/docs` y guarda.
4. En un par de minutos tu app estará en
   `https://TU_USUARIO.github.io/superbuscador/`.

### Instalarla en el celular

- **Android (Chrome):** abre la dirección → menú ⋮ → *Agregar a pantalla de inicio* / *Instalar app*.
- **iPhone (Safari):** abre la dirección → botón Compartir → *Agregar a inicio*.

### Actualizar los canales

Ejecuta `actualizar.bat` (Windows) o `sh actualizar.sh` (Mac/Linux/Termux).
Busca canales nuevos, exporta la lista y la sube; la app la toma sola la
próxima vez que la abras con internet. Sin internet sigue funcionando con la
última lista descargada.

### ¿No tienes computadora encendida?

Puedes correr el descubridor en un **Android viejo con Termux** (gratis, desde F-Droid):
```bash
pkg install python git
pip install telethon python-dotenv
```
y luego copiar el proyecto y usar `sh actualizar.sh`.

## Archivos

| Archivo | Qué hace |
|---|---|
| `config.py` | Credenciales, palabras a buscar y ritmos |
| `descubrir.py` | Userbot que encuentra canales (Telethon) |
| `db.py` | Base SQLite con búsqueda de texto completo |
| `bot.py` | Bot de búsqueda con páginas (aiogram), opcional |
| `generar_sesion.py` | Crea la SESION_STRING para GitHub (una vez) |
| `.github/workflows/` | La tarea diaria automática en GitHub |
| `exportar.py` | Genera `docs/canales.json` para la app |
| `docs/` | La app del celular (PWA) |
| `actualizar.sh` / `.bat` | Descubre, exporta y publica en un paso |
