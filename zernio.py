"""Cliente mínimo de la API de Zernio (https://docs.zernio.com)."""
import os
from pathlib import Path

import requests

BASE = "https://zernio.com/api/v1"


def _h():
    return {"Authorization": f"Bearer {os.environ['ZERNIO_API_KEY']}"}


def cuentas():
    r = requests.get(f"{BASE}/accounts", headers=_h(), timeout=30)
    r.raise_for_status()
    data = r.json()
    return data.get("accounts", data) if isinstance(data, dict) else data


def asins_recientes(paginas=3):
    """ASINs de Amazon que ya aparecen en publicaciones de Zernio (para nunca repetir un producto)."""
    import re
    out = set()
    for pag in range(1, paginas + 1):
        try:
            r = requests.get(f"{BASE}/posts", headers=_h(), params={"page": pag, "limit": 100}, timeout=30)
            r.raise_for_status()
            d = r.json()
        except Exception as e:  # noqa: BLE001
            print(f"  ! no pude leer publicaciones de Zernio ({e})")
            break
        posts = d.get("posts", d.get("data", [])) if isinstance(d, dict) else d
        if not posts:
            break
        for x in posts:
            out |= set(re.findall(r"/dp/([A-Z0-9]{10})", str(x.get("content", ""))))
    return out


def subir_video(ruta: Path) -> str:
    """Pide URL prefirmada, sube el MP4 y devuelve la URL pública."""
    r = requests.post(f"{BASE}/media/presign", headers=_h(),
                      json={"filename": ruta.name, "contentType": "video/mp4"}, timeout=30)
    r.raise_for_status()
    p = r.json()
    with open(ruta, "rb") as f:
        up = requests.put(p["uploadUrl"], data=f, headers={"Content-Type": "video/mp4"}, timeout=600)
    up.raise_for_status()
    return p["publicUrl"]


def titulo_youtube(nombre: str) -> str:
    """Título del Short (YouTube lo exige, máx. 100 caracteres)."""
    t = f"{nombre} #shorts #amazonfinds"
    return t if len(t) <= 100 else nombre[:100]


def plataformas(caption_con_link: str, titulo: str):
    out = []
    if os.getenv("ZERNIO_INSTAGRAM_ID"):
        # Un solo video sin contentType = Reel
        out.append({"platform": "instagram", "accountId": os.environ["ZERNIO_INSTAGRAM_ID"],
                    "platformSpecificData": {"shareToFeed": True}})
    if os.getenv("ZERNIO_TIKTOK_ID"):
        out.append({"platform": "tiktok", "accountId": os.environ["ZERNIO_TIKTOK_ID"]})
    if os.getenv("ZERNIO_YOUTUBE_ID"):
        out.append({"platform": "youtube", "accountId": os.environ["ZERNIO_YOUTUBE_ID"],
                    "customContent": caption_con_link,
                    "platformSpecificData": {"title": titulo_youtube(titulo), "visibility": "public",
                                             "madeForKids": False}})
    if os.getenv("ZERNIO_FACEBOOK_ID"):
        out.append({"platform": "facebook", "accountId": os.environ["ZERNIO_FACEBOOK_ID"],
                    "customContent": caption_con_link})
    return out


def publicar(url_video, caption, caption_con_link, titulo, cuando_iso=None, tags=None):
    plats = plataformas(caption_con_link, titulo)
    if not plats:
        raise SystemExit("No hay cuentas en .env (ZERNIO_INSTAGRAM_ID, ZERNIO_TIKTOK_ID...)")
    body = {
        "content": caption,
        "title": titulo[:100],
        "tags": tags or [],
        "mediaItems": [{"type": "video", "url": url_video}],
        "platforms": plats,
        "timezone": os.getenv("ZONA_HORARIA", "America/New_York"),
    }
    if os.getenv("ZERNIO_PROFILE_ID"):
        body["profileId"] = os.environ["ZERNIO_PROFILE_ID"]
    if cuando_iso:
        body["scheduledFor"] = cuando_iso
    else:
        body["publishNow"] = True
    if os.getenv("ZERNIO_TIKTOK_ID"):
        body["tiktokSettings"] = {
            "privacy_level": "PUBLIC_TO_EVERYONE",
            "allow_comment": True, "allow_duet": True, "allow_stitch": True,
            "commercial_content_type": os.getenv("TIKTOK_COMMERCIAL_TYPE", "none"),
            "content_preview_confirmed": True, "express_consent_given": True,
            "media_type": "video",
        }
    r = requests.post(f"{BASE}/posts", headers=_h(), json=body, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Zernio {r.status_code}: {r.text[:500]}")
    return r.json()


def publicar_historia(url_video, cuando_iso=None):
    """Historia de Instagram con el mismo video del reel."""
    body = {
        "content": "",
        "mediaItems": [{"type": "video", "url": url_video}],
        "platforms": [{"platform": "instagram", "accountId": os.environ["ZERNIO_INSTAGRAM_ID"],
                       "platformSpecificData": {"contentType": "story"}}],
        "timezone": os.getenv("ZONA_HORARIA", "America/New_York"),
    }
    if os.getenv("ZERNIO_PROFILE_ID"):
        body["profileId"] = os.environ["ZERNIO_PROFILE_ID"]
    if cuando_iso:
        body["scheduledFor"] = cuando_iso
    else:
        body["publishNow"] = True
    r = requests.post(f"{BASE}/posts", headers=_h(), json=body, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Zernio historia {r.status_code}: {r.text[:300]}")
    return r.json()
