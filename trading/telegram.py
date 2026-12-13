"""Envía los reels al grupo de Telegram (secretos TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID)."""
import os

import requests

LINK_AXI = "https://www.axi.com/int/live-account?promocode=4713528"
LINK_COPIA = "https://axicom.onelink.me/MfaL/7y2dtuyu"
LINK_GUIA = "https://lo-recomiendo.github.io/recommending/copia/"


def _api(metodo):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/{metodo}"


def activo():
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))


def texto(caption):
    """En Telegram los links sí se pueden tocar: cambia 'link en mi perfil' por los links reales."""
    lineas = [l for l in caption.splitlines() if "link en mi perfil" not in l.lower() and not l.startswith("#")]
    cuerpo = "\n".join(lineas).strip()
    links = (f"\n\n👉 Abre tu cuenta en Axi: {LINK_AXI}\n"
             f"📲 Copia la cuenta: {LINK_COPIA}\n"
             f"📖 Guía paso a paso: {LINK_GUIA}")
    return (cuerpo[: 1024 - len(links) - 5] + links)[:1024]


def enviar_video(ruta, caption):
    with open(ruta, "rb") as f:
        r = requests.post(_api("sendVideo"), data={
            "chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(), "caption": texto(caption),
            "supports_streaming": "true"}, files={"video": f}, timeout=300)
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(f"Telegram: {d}")
    print("  ✓ enviado a Telegram")


def grupos():
    """Muestra los grupos donde está el bot (para sacar el TELEGRAM_CHAT_ID)."""
    d = requests.get(_api("getUpdates"), timeout=30).json()
    vistos = {}
    for u in d.get("result", []):
        for k in ("message", "my_chat_member", "channel_post"):
            chat = (u.get(k) or {}).get("chat")
            if chat:
                vistos[chat["id"]] = chat.get("title") or chat.get("username")
    me = requests.get(_api("getMe"), timeout=30).json().get("result", {})
    print(f"Bot: @{me.get('username')}")
    for cid, nombre in vistos.items():
        print(f"  Grupo: {nombre}  ->  TELEGRAM_CHAT_ID = {cid}")
    if not vistos:
        print("  No veo grupos: agrega el bot al grupo y escribe un mensaje en el grupo.")
