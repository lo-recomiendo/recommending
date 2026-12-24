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


def subir(ruta, caption, lang="es"):
    """Sube el video como Short público. Devuelve el link del video."""
    tok = _token()
    meta = {
        "snippet": {"title": titulo_de(caption), "description": caption[:4900],
                    "categoryId": "27",  # Educación
                    "defaultLanguage": lang, "defaultAudioLanguage": lang,
                    "tags": ["trading", "algorithmic trading", "copy trading", "gold", "XAUUSD", "trading bot"]},
        "status": {"privacyStatus": os.getenv("YT_PRIVACIDAD", "public"), "selfDeclaredMadeForKids": False},
    }
    ini = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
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
    print(f"  ✓ YouTube: https://youtube.com/shorts/{vid} ({estado})")
    return f"https://youtube.com/shorts/{vid} ({estado})"


def verificar():
    tok = _token()
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                     headers={"Authorization": f"Bearer {tok}"}, timeout=30)
    r.raise_for_status()
    for c in r.json().get("items", []):
        print(f"✓ YouTube conectado al canal: {c['snippet']['title']} ({c['id']})")
