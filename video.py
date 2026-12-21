"""Arma un reel vertical 1080x1920: fotos con zoom lento + voz + subtítulos grandes."""
import asyncio
import os
import shutil
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
AQUI = Path(__file__).parent
FUENTES = [
    AQUI / "assets" / "DejaVuSans-Bold.ttf",
    Path("C:/Windows/Fonts/arialbd.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]


def _fuente(tam):
    for f in FUENTES:
        if f.exists():
            return ImageFont.truetype(str(f), tam)
    return ImageFont.load_default(tam)


def _ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _duracion(ruta):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


# ---------- voz ----------
async def _edge(texto, voz, ruta):
    import edge_tts
    await edge_tts.Communicate(texto, voz, rate="+8%").save(str(ruta))


def voz(texto, voz_id, ruta):
    """Voz neural gratis (edge-tts). Si no hay internet, deja silencio del largo del texto."""
    try:
        asyncio.run(_edge(texto, voz_id, ruta))
        if ruta.exists() and ruta.stat().st_size > 1000:
            return
    except Exception as e:  # noqa: BLE001
        print(f"  ! voz falló ({e}); uso silencio")
    seg = max(1.8, len(texto.split()) * 0.38)
    _ff("-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{seg:.2f}", "-q:a", "4", str(ruta))


# ---------- imágenes ----------
def fondo(img_path, ruta):
    """Foto centrada sobre su propia versión desenfocada (sin bandas negras)."""
    im = Image.open(img_path).convert("RGB")
    bg = ImageOps.fit(im, (W, H)).resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(12))
    bg = bg.resize((W, H)).point(lambda v: int(v * 0.55))
    fg = ImageOps.contain(im, (W - 80, int(H * 0.62)))
    bg.paste(fg, ((W - fg.width) // 2, int(H * 0.16)))
    bg.save(ruta)


def subtitulo(texto, aviso, ruta, destacado=False):
    """PNG transparente con el texto grande abajo y el aviso #ad arriba."""
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = _fuente(78 if destacado else 66)
    lineas = textwrap.wrap(texto, width=20 if destacado else 24)
    alto = len(lineas) * int(f.size * 1.25)
    y = int(H * 0.80) - alto // 2
    for ln in lineas:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y), ln, font=f, fill="#FFFFFF" if not destacado else "#FFE14D",
               stroke_width=7, stroke_fill="#000000")
        y += int(f.size * 1.25)
    fa = _fuente(34)
    d.rounded_rectangle((30, 60, 30 + d.textlength(aviso, font=fa) + 40, 120), 14, fill=(0, 0, 0, 150))
    d.text((50, 70), aviso, font=fa, fill="#FFFFFF")
    capa.save(ruta)


# ---------- ensamblado ----------
def crear_reel(segmentos, imagenes, salida, voz_id, aviso="#ad · Link de afiliado", musica=None):
    tmp = salida.with_suffix("")
    tmp.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, texto in enumerate(segmentos):
        a = tmp / f"v{i}.mp3"
        voz(texto, voz_id, a)
        dur = _duracion(a) + 0.25
        img = imagenes[i % len(imagenes)]
        fb, sb = tmp / f"f{i}.png", tmp / f"s{i}.png"
        fondo(img, fb)
        subtitulo(texto, aviso, sb, destacado=(i == 0))
        n = int(dur * FPS)
        zoom = f"zoompan=z='min(zoom+0.0009,1.10)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS}"
        c = tmp / f"c{i}.mp4"
        _ff("-loop", "1", "-i", str(fb), "-i", str(sb), "-i", str(a),
            "-filter_complex", f"[0]{zoom}[bg];[bg][1]overlay=0:0,format=yuv420p[v];[2]apad,aresample=44100[a]",
            "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "160k", "-ac", "2", str(c))
        clips.append(c)

    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    unido = tmp / "unido.mp4"
    _ff("-f", "concat", "-safe", "0", "-i", str(lista), "-c", "copy", str(unido))

    if musica and Path(musica).exists():
        _ff("-i", str(unido), "-stream_loop", "-1", "-i", str(musica),
            "-filter_complex", "[1]volume=0.12[m];[0:a][m]amix=inputs=2:duration=first[a]",
            "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart", str(salida))
    else:
        _ff("-i", str(unido), "-c", "copy", "-movflags", "+faststart", str(salida))
    shutil.rmtree(tmp, ignore_errors=True)
    return salida


# ---------- historia de Instagram ----------
def crear_historia(reel, salida, texto="LINK IN BIO ↑"):
    """Copia del reel con un letrero grande que manda a la bio (las historias por API no llevan link)."""
    tmp = salida.with_suffix(".png")
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    f = _fuente(46)
    w = d.textlength(texto, font=f)
    x0, y0 = (W - w) / 2 - 30, 210  # arriba, debajo del nombre de la cuenta
    d.rounded_rectangle((x0, y0, x0 + w + 60, y0 + 80), 40, fill=(255, 225, 77, 235))
    d.text((W / 2, y0 + 40), texto, font=f, fill="#0E2433", anchor="mm")
    capa.save(tmp)
    _ff("-i", str(reel), "-i", str(tmp), "-filter_complex", "[0][1]overlay=0:0,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "copy",
        "-movflags", "+faststart", str(salida))
    tmp.unlink(missing_ok=True)
    return salida
