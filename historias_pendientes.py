"""Crea las historias de Instagram para reels que ya estaban programados (se corre una vez)."""
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

AQUI = Path(__file__).parent
load_dotenv(AQUI / ".env")
import video  # noqa: E402
import zernio  # noqa: E402

REGISTRO = AQUI / "salida" / "registro.csv"
HECHAS = AQUI / "salida" / "historias.csv"


def url_del_video(post_id):
    r = requests.get(f"{zernio.BASE}/posts/{post_id}", headers=zernio._h(), timeout=30)
    r.raise_for_status()
    d = r.json()
    post = d.get("post", d)
    for m in post.get("mediaItems", []):
        if m.get("url"):
            return m["url"]
    raise RuntimeError("el post no tiene video")


def main():
    tz = ZoneInfo(os.getenv("ZONA_HORARIA", "America/New_York"))
    ahora = datetime.now(tz)
    hechas = set()
    if HECHAS.exists():
        with open(HECHAS, encoding="utf-8") as f:
            hechas = {r["post_id"] for r in csv.DictReader(f)}
    with open(REGISTRO, encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if r["estado"] == "programado" and r["detalle"] not in hechas]

    tmp = AQUI / "salida" / "tmp_hist"
    tmp.mkdir(parents=True, exist_ok=True)
    for r in filas:
        cuando = datetime.fromisoformat(r["cuando"]) if r["cuando"] not in ("", "ahora") else None
        hora = (cuando + timedelta(minutes=5)) if cuando and cuando + timedelta(minutes=5) > ahora + timedelta(minutes=10) else None
        print(f"▶ {r['nombre']} → historia {hora.isoformat() if hora else 'ahora'}", flush=True)
        try:
            url = url_del_video(r["detalle"])
            reel = tmp / f"{r['asin']}.mp4"
            reel.write_bytes(requests.get(url, timeout=120).content)
            texto = "LINK EN MI PERFIL ↑" if r.get("idioma") == "es" else "LINK IN BIO ↑"
            hist = video.crear_historia(reel, tmp / f"{r['asin']}_historia.mp4", texto)
            res = zernio.publicar_historia(zernio.subir_video(hist), hora.isoformat() if hora else None)
            nuevo = not HECHAS.exists()
            with open(HECHAS, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["post_id", "historia_id", "cuando"])
                if nuevo:
                    w.writeheader()
                w.writerow({"post_id": r["detalle"], "historia_id": (res.get("post") or res).get("_id", ""),
                            "cuando": hora.isoformat() if hora else "ahora"})
            print("  ✓ listo", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"  ✗ {e}", flush=True)


if __name__ == "__main__":
    main()
