"""Envía los reels al grupo de Telegram (secretos TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID)."""
import os

import requests

LINK_AXI = "https://www.axi.com/int/live-account?promocode=4713528"
LINK_COPIA = "https://axicom.onelink.me/MfaL/7y2dtuyu"
LINK_GUIA = "https://lo-recomiendo.github.io/recommending/copia/"
LINK_GUIA_EN = "https://lo-recomiendo.github.io/recommending/copy/"
CODIGO_DARWINEX = "DWZ2336530MGM"


def _api(metodo):
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/{metodo}"


def activo():
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))


def texto(caption, lang="es"):
    """En Telegram los links sí se pueden tocar: cambia 'link en mi perfil' por los links reales."""
    lineas = [l for l in caption.splitlines()
              if "link en mi perfil" not in l.lower() and "link in my bio" not in l.lower()
              and "link in bio" not in l.lower() and not l.startswith("#")
              and "t.me/ATAlgoTrading" not in l and "@ATAlgoTradingbot" not in l]
    cuerpo = "\n".join(lineas).strip()
    if lang == "en":
        links = (f"\n\n🇬🇧 English version\n🤖 Want the bot to trade for you?\n👉 Open your Axi account: {LINK_AXI}\n"
                 f"📲 Copy the account: {LINK_COPIA}\n"
                 f"📖 Step-by-step guide: {LINK_GUIA_EN}\n"
                 f"💬 Questions? Message @ATAlgoTradingbot")
    else:
        links = (f"\n\n🤖 ¿Quieres que el bot opere por ti?\n👉 Abre tu cuenta en Axi: {LINK_AXI}\n"
                 f"📲 Copia la cuenta: {LINK_COPIA}\n"
                 f"📖 Guía paso a paso: {LINK_GUIA}\n"
                 f"💬 ¿Preguntas? Escríbele a @ATAlgoTradingbot")
    return (cuerpo[: 1024 - len(links) - 5] + links)[:1024]


def darwinex(lang="es"):
    if lang == "en":
        return (f"🧑‍💻 Are you a trader? Darwinex Zero lets you build a verified track record on a virtual account "
                f"and qualify for allocated capital. Referral code for 25% off: {CODIGO_DARWINEX}\n"
                "Allocations depend on performance and are not guaranteed.")
    return (f"🧑‍💻 ¿Eres trader? Darwinex Zero te deja crear un historial verificado en una cuenta virtual y optar a "
            f"capital asignado. Código de referido con 25 % de descuento: {CODIGO_DARWINEX}\n"
            "Las asignaciones dependen del rendimiento y no están garantizadas.")


def enviar_mensaje(texto_msg):
    r = requests.post(_api("sendMessage"), data={
        "chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(), "text": texto_msg[:4096],
        "disable_web_page_preview": "false"}, timeout=60)
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(f"Telegram: {d}")
    print("  ✓ mensaje enviado a Telegram")


def enviar_video(ruta, caption, lang="es"):
    with open(ruta, "rb") as f:
        r = requests.post(_api("sendVideo"), data={
            "chat_id": os.environ["TELEGRAM_CHAT_ID"].strip(), "caption": texto(caption, lang),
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
        print("  No veo grupos en mensajes recientes.")
    cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if cid:
        chat = requests.get(_api("getChat"), params={"chat_id": cid}, timeout=30).json()
        if not chat.get("ok"):
            print(f"  ! No encuentro {cid}: {chat.get('description')}")
            return
        c = chat["result"]
        m = requests.get(_api("getChatMember"), params={"chat_id": cid, "user_id": me.get("id")},
                         timeout=30).json().get("result", {})
        puede = m.get("status") == "creator" or (m.get("status") == "administrator" and
                                                 m.get("can_post_messages", True))
        print(f"  Canal: {c.get('title')} ({cid}) -> bot es {m.get('status')}; "
              f"{'PUEDE publicar' if puede else 'NO puede publicar'}")


def enviar_texto(texto, fijar=False):
    cid = os.environ["TELEGRAM_CHAT_ID"].strip()
    d = requests.post(_api("sendMessage"), data={"chat_id": cid, "text": texto,
                                                 "disable_web_page_preview": "true"}, timeout=60).json()
    if not d.get("ok"):
        raise RuntimeError(f"Telegram: {d}")
    print("  ✓ mensaje enviado a Telegram")
    if fijar:
        p = requests.post(_api("pinChatMessage"), data={"chat_id": cid, "message_id": d["result"]["message_id"],
                                                        "disable_notification": "true"}, timeout=60).json()
        print("  ✓ fijado" if p.get("ok") else f"  ! no se pudo fijar (dale al bot permiso de editar/fijar): {p}")
    return d["result"]["message_id"]
