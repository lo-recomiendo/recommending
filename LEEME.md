# Fábrica de Reels Amazon USA → Zernio (automática)

Todos los días, sin que hagas nada:
1. Busca productos en tendencia en Amazon.com (Movers & Shakers / más vendidos).
2. Descarta los de menos de 4.2★ o menos de 200 reseñas.
3. Escribe el guion en inglés (con Claude, si pones la clave).
4. Arma el reel 1080x1920 con voz, subtítulos y el aviso #ad.
5. Lo sube a Zernio y lo programa en Instagram, TikTok, YouTube Shorts y Facebook (9am, 1pm y 7pm, hora de Nueva York).
6. Anota todo en `salida/registro.csv` para no repetir productos.

## Opción A: en la nube con GitHub (gratis, sin PC encendida)
1. Crea un repositorio **privado** en github.com y sube esta carpeta (sin el archivo `.env`).
2. Ve a Settings → Secrets and variables → Actions → **New repository secret** y crea un secret por cada clave de `.env.example`
   (ZERNIO_API_KEY, ZERNIO_INSTAGRAM_ID, AMAZON_TAG, RAINFOREST_API_KEY, ANTHROPIC_API_KEY, etc.).
3. Ve a Actions → fabrica-reels → **Run workflow** para probarlo. Después corre solo todos los días a las 5:17 am.
4. Los videos de cada día se pueden descargar desde esa corrida (en Artifacts) durante 7 días.

## Opción B: en tu VPS o PC con Windows
1. Instala Python 3.11 o más nuevo y FFmpeg (`winget install Gyan.FFmpeg`).
2. `pip install -r requirements.txt`
3. Copia `.env.example` como `.env` y llénalo.
4. Prueba con `python fabrica.py auto`.
5. En el Programador de tareas, crea una tarea diaria a las 5:30 am que ejecute `publicar.bat`. El registro queda en `salida\log.txt`.

## Comandos
- `python fabrica.py cuentas` muestra los IDs de tus redes en Zernio.
- `python fabrica.py buscar` solo busca productos y los agrega a productos.csv.
- `python fabrica.py crear` solo hace los videos, para revisarlos.
- `python fabrica.py auto` hace todo.

## Fuente de productos
- **Rainforest API**: trae los Movers & Shakers reales. Tiene 100 llamadas gratis y luego cuesta $59/mes. Cada día usa unas 8 a 15 llamadas.
- **Amazon Creators API**: es gratis, pero Amazon solo te da acceso con 10 ventas en 30 días. Cuando la tengas, pon AMAZON_CREDENTIAL_ID y AMAZON_CREDENTIAL_SECRET y la fábrica la usará sola.
