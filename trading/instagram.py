"""Publica reels e historias en @algotrading.oro con la API oficial de Instagram."""
import os
import time

import requests

VERSION = "v21.0"


def _base():
    tok = os.environ["IG_TRADING_TOKEN"].strip()
    host = "graph.instagram.com" if tok.startswith("IG") else "graph.facebook.com"
    return f"https://{host}/{VERSION}", tok, os.environ["IG_TRADING_USER_ID"].strip()


def _ok(r):
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram {r.status_code}: {r.text[:500]}")
    return r.json()


def verificar():
    base, tok, uid = _base()
    d = _ok(requests.get(f"{base}/{uid}", params={"fields": "username,media_count", "access_token": tok}, timeout=30))
    print(f"Conectado a @{d.get('username')} ({d.get('media_count')} publicaciones)")
    return d


def publicar(video_url, caption="", tipo="REELS"):
    base, tok, uid = _base()
    datos = {"media_type": tipo, "video_url": video_url, "access_token": tok}
    if tipo == "REELS":
        datos.update(caption=caption, share_to_feed="true")
    cid = _ok(requests.post(f"{base}/{uid}/media", data=datos, timeout=60))["id"]
    for _ in range(60):
        time.sleep(10)
        st = _ok(requests.get(f"{base}/{cid}", params={"fields": "status_code,status", "access_token": tok},
                              timeout=30))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram no procesó el video: {st}")
    else:
        raise RuntimeError("Instagram tardó más de 10 minutos procesando el video")
    mid = _ok(requests.post(f"{base}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok},
                            timeout=60))["id"]
    link = ""
    try:
        link = _ok(requests.get(f"{base}/{mid}", params={"fields": "permalink", "access_token": tok},
                                timeout=30)).get("permalink", "")
    except RuntimeError:
        pass
    print(f"  ✓ {tipo} publicado {link or mid}")
    return mid, link
