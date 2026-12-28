"""Sube los reels de AT Algo al canal de YouTube (@ATAlgoTrading) con la API oficial y gratis de YouTube.

Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (del canal AT Algo Gold Breakout).
Mientras Google no apruebe la revisión del proyecto, YouTube deja los videos como privados.
"""
import json
import os
import re

import requests


def activo():
    return all(os.getenv(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def _token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def titulo_de(caption):
    """Primera línea del texto, sin emojis raros, máx. 100 caracteres con #shorts."""
    primera = next((l.strip() for l in caption.splitlines() if l.strip()), "AT Algo Gold Breakout")
    primera = re.sub(r"\s+", " ", primera)
    t = f"{primera} #shorts"
    return t if len(t) <= 100 else primera[:91].rstrip() + "… #shorts"


def subir(ruta, caption, lang="es", titulo=None, short=True, localizaciones=None):
    """Sube el video (Short por defecto, o video normal con short=False). Devuelve el link."""
    tok = _token()
    meta = {
        "snippet": {"title": titulo or titulo_de(caption), "description": caption[:4900],
                    "categoryId": "27",  # Educación
                    "defaultLanguage": lang, "defaultAudioLanguage": lang,
                    "tags": ["trading", "algorithmic trading", "copy trading", "gold", "XAUUSD", "trading bot"]},
        "status": {"privacyStatus": os.getenv("YT_PRIVACIDAD", "public"), "selfDeclaredMadeForKids": False},
    }
    partes = "snippet,status"
    if localizaciones:
        meta["localizations"] = localizaciones  # título y descripción en otros idiomas
        partes += ",localizations"
    ini = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=" + partes,
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                 "X-Upload-Content-Type": "video/mp4"},
        data=json.dumps(meta), timeout=60)
    if ini.status_code >= 400:
        raise RuntimeError(f"YouTube {ini.status_code}: {ini.text[:300]}")
    with open(ruta, "rb") as f:
        up = requests.put(ini.headers["Location"], data=f, headers={"Content-Type": "video/mp4"}, timeout=900)
    if up.status_code >= 400:
        raise RuntimeError(f"YouTube subida {up.status_code}: {up.text[:300]}")
    vid = up.json()["id"]
    estado = up.json().get("status", {}).get("privacyStatus", "")
    url = f"https://youtube.com/shorts/{vid}" if short else f"https://youtu.be/{vid}"
    print(f"  ✓ YouTube: {url} ({estado})")
    return f"{url} ({estado})"


def verificar():
    tok = _token()
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    r.raise_for_status()
    for c in r.json().get("items", []):
        print(f"✓ YouTube conectado al canal: {c['snippet']['title']} ({c['id']})")
    info = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": tok}, timeout=30).json()
    alcance = info.get("scope", "")
    print("  permisos del token:", alcance)
    ok = any(s in alcance for s in ("auth/youtube.force-ssl", "auth/youtube ", "auth/youtubepartner")) or alcance.endswith("auth/youtube")
    print("  ✓ puede subir subtítulos" if ok else "  ! sin permiso para subtítulos (falta youtube.force-ssl)")


def subtitulos(video_id, idioma, nombre, srt):
    """Sube una pista de subtítulos (.srt). Necesita el permiso youtube.force-ssl en el token."""
    tok = _token()
    limite = "xxATALGOxx"
    meta = json.dumps({"snippet": {"videoId": video_id, "language": idioma, "name": nombre, "isDraft": False}})
    cuerpo = (f"--{limite}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
              f"--{limite}\r\nContent-Type: application/octet-stream\r\n\r\n{srt}\r\n--{limite}--\r\n").encode("utf-8")
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": f"multipart/related; boundary={limite}"},
                      data=cuerpo, timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"YouTube {r.status_code}: {r.text[:300]}")
    print(f"  ✓ subtítulos {idioma} subidos")
