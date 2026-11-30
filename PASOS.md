# Guía fácil — todo gratis, sin computadora prendida

GitHub buscará canales **todos los días por ti** y actualizará la app de tu
celular. Lo configuras una sola vez (unos 20 minutos) desde el navegador.

> Usa una **cuenta secundaria de Telegram** (otro número) para esto, no tu cuenta personal.

---

## 1. Consigue tus claves de Telegram

1. Entra a **https://my.telegram.org** con el número de la cuenta secundaria.
2. Toca **API development tools**.
3. Llena *App title* (ej. `superbuscador`) y *Short name* (ej. `sbuscador`), y crea la app.
4. Anota el **api_id** (un número) y el **api_hash** (letras y números).

## 2. Sube el proyecto a GitHub

1. Crea una cuenta gratis en **https://github.com**.
2. Arriba a la derecha toca **+ → New repository**.
   - Nombre: `superbuscador`
   - Márcalo como **Public** (así todo es gratis)
   - Toca **Create repository**.
3. En la página del repositorio toca **uploading an existing file**.
4. Descomprime el ZIP en tu computadora y **arrastra todo lo que hay dentro de
   la carpeta `superbuscador`** (incluida la carpeta `.github`) a la página.
   Luego toca **Commit changes**.

   > Si no ves la carpeta `.github` en Windows, activa *Vista → Elementos ocultos*.

## 3. Genera tu "sesión" de Telegram (una sola vez)

1. En tu repositorio toca el botón verde **Code → pestaña Codespaces →
   Create codespace on main**. Se abre un editor con una terminal abajo.
2. En la terminal escribe:
   ```
   pip install telethon
   python generar_sesion.py
   ```
3. Escribe tu **API_ID** y tu **API_HASH**, luego el número de la cuenta
   secundaria (con +52) y el código que te llegue por Telegram.
4. Al final aparece un **texto muy largo**. Cópialo completo.
5. Cierra el Codespace (en GitHub: **Code → Codespaces → ⋯ → Delete**) para
   no gastar horas gratuitas.

## 4. Guarda tus claves como secretos

En tu repositorio: **Settings → Secrets and variables → Actions →
New repository secret**. Crea estos 3 (uno por uno):

| Name | Secret |
|---|---|
| `API_ID` | tu api_id |
| `API_HASH` | tu api_hash |
| `SESION_STRING` | el texto largo del paso 3 |

Los secretos quedan ocultos: nadie puede verlos, aunque el repositorio sea público.

## 5. Activa la página de la app

**Settings → Pages →** en *Build and deployment* elige
**Deploy from a branch**, rama **main**, carpeta **/docs** → **Save**.

## 6. Corre la primera búsqueda

1. Pestaña **Actions** (si pide confirmar, toca *I understand… enable them*).
2. Elige **Buscar canales → Run workflow → Run workflow**.
3. Tarda hasta 2 horas. Cuando salga la palomita verde ✅, ya hay canales.

Desde ahora se repite **solo, todos los días**, y la lista crece cada vez.

## 7. Instala la app en tu celular

Abre en el celular: **`https://TU_USUARIO.github.io/superbuscador/`**

- **Android (Chrome):** menú ⋮ → **Instalar app** o **Agregar a pantalla de inicio**.
- **iPhone (Safari):** botón Compartir → **Agregar a inicio**.

¡Listo! 🎉

---

### Preguntas comunes

**¿Quiero buscar otro tema?** En GitHub abre `config.py`, toca el lápiz ✏️,
cambia `TERMINOS` y `PALABRAS_CLAVE`, y guarda. Al día siguiente se busca solo.

**¿Sale una ✗ roja en Actions?** Ábrela para leer el error. Si dice que la
`SESION_STRING` no es válida, repite el paso 3 y actualiza ese secreto.

**¿Cuesta algo?** No. Actions y Pages son gratis en repositorios públicos.
Codespaces da horas gratis cada mes y solo lo usas unos minutos una vez.
