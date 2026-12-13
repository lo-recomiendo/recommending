// Bot de respuestas automáticas de @ATAlgoTradingbot (Cloudflare Worker).
// Variables en Cloudflare: BOT_TOKEN (secreto) y OWNER_ID (tu ID de Telegram, lo da /miid).
// Después de publicar, abre https://<tu-worker>.workers.dev/setup una vez.

const NOMBRE = "AT Algo Gold Breakout";
const LINK_AXI = "https://www.axi.com/int/live-account?promocode=4713528";
const LINK_COPIA = "https://axicom.onelink.me/MfaL/7y2dtuyu";
const LINK_GUIA = "https://lo-recomiendo.github.io/recommending/copia/";
const STATS = "https://lo-recomiendo.github.io/recommending/trading/stats.json";
const CANAL = "https://t.me/ATAlgoTrading";
const AVISO = "⚠️ Alto riesgo: puedes perder tu dinero. Resultados pasados no garantizan resultados futuros. No es asesoría financiera.";

const MENU = {
  inline_keyboard: [
    [{ text: "📲 Cómo copiar", callback_data: "copiar" }, { text: "💵 Cuánto cobro", callback_data: "cobro" }],
    [{ text: "💰 Monto mínimo", callback_data: "minimo" }, { text: "📊 Resultados", callback_data: "resultados" }],
    [{ text: "⚠️ Riesgos", callback_data: "riesgo" }, { text: "🌎 Países", callback_data: "paises" }],
    [{ text: "🛑 Dejar de copiar", callback_data: "parar" }, { text: "🙋 Hablar con una persona", callback_data: "humano" }],
  ],
};

const R = {
  inicio: `👋 Hola, soy el asistente de *${NOMBRE}*, una cuenta de copy trading en Axi operada por un bot en oro (XAUUSD).\n\nElige una opción o escribe tu pregunta 👇`,
  copiar: `📲 *Cómo copiar ${NOMBRE}*\n\n1. Abre tu cuenta en Axi y deposita: [abrir cuenta](${LINK_AXI})\n2. Descarga la app *Axi Copy Trading* y regístrate dentro de la app.\n3. Busca *${NOMBRE}* (o toca [este link](${LINK_COPIA})), elige cuánto asignar y toca *Copiar*.\n\nGuía con fotos: [paso a paso](${LINK_GUIA})\n\n${AVISO}`,
  cobro: `💵 *Comisión*\n\nCobro una comisión de rendimiento del *20 %*, solo sobre ganancias. Si la cuenta no gana, no cobro.\n\nAxi la descuenta automáticamente: nunca me envías dinero a mí. Axi no cobra comisión extra por copiar.`,
  minimo: `💰 *Monto mínimo*\n\nAxi no exige un mínimo para copiar, pero recomienda empezar con unos *250 USD* para poder manejar el riesgo.\n\nEmpieza solo con dinero que puedas permitirte perder.`,
  riesgo: `⚠️ *Riesgos*\n\n• Es trading de CFDs con apalancamiento: puedes perder parte o todo lo que copies.\n• La caída máxima histórica está en los resultados; puede ser mayor en el futuro.\n• El historial es corto (desde septiembre 2026).\n• Un bot también pierde: ninguna estrategia gana siempre.\n\nEsto no es asesoría financiera.`,
  paises: `🌎 *Países*\n\nPuedes copiar si Axi acepta clientes de tu país. *No está disponible para residentes de EE. UU.* Copy trading tampoco está disponible en Australia ni Nueva Zelanda.\n\nAl abrir la cuenta, Axi te dice si tu país está habilitado.`,
  parar: `🛑 *Dejar de copiar*\n\nPuedes dejar de copiar cuando quieras: en la app *Axi Copy Trading* → *Accounts* → elige la señal → deja de copiar. Tu dinero sigue en tu cuenta de Axi.`,
  bot: `🤖 La cuenta la opera un bot propio con reglas fijas, solo en oro (XAUUSD). No vendo ni comparto el bot: la única forma de usarlo es copiando la cuenta en Axi.`,
  consejo: `🙏 No puedo decirte si debes invertir ni cuánto: eso depende de tu situación y no es asesoría financiera. Lo que sí puedo darte son los datos (📊 Resultados) y los riesgos (⚠️ Riesgos) para que decidas tú.`,
  humano: `🙋 Escribe tu pregunta en un mensaje y se la paso a una persona. Te responde por aquí apenas pueda.`,
  pasado: `✅ Le pasé tu mensaje a una persona. Te responde por aquí apenas pueda.\n\nMientras tanto, puedes ver las respuestas rápidas 👇`,
};

const CLAVES = [
  ["consejo", /(deber[ií]a|me conviene|vale la pena|es seguro|recomiendas|cu[aá]nto (invierto|meto|pongo))/i],
  ["bot", /(qu[eé] (bot|robot|ea)|cu[aá]l (bot|robot|ea)|nombre del (bot|robot|ea)|vend|comprar el|expert advisor)/i],
  ["parar", /(dejar de copiar|parar|detener|cancelar|salir)/i],
  ["cobro", /(cobr|comisi|fee|porcentaje|20 ?%)/i],
  ["minimo", /(m[ií]nimo|cu[aá]nto (necesito|hay que|debo)|dep[oó]sito)/i],
  ["resultados", /(resultado|ganan|rentab|gananc|drawdown|ca[ií]da|p[eé]rdida|myfxbook|%)/i],
  ["riesgo", /(riesgo|perder|seguro|estaf|scam|confiable)/i],
  ["paises", /(pa[ií]s|venezuela|colombia|m[eé]xico|argentina|chile|per[uú]|espa[ñn]a|\busa\b|estados unidos|ee\.? ?uu)/i],
  ["copiar", /(copi|c[oó]mo (empiezo|entro|hago|abro)|abrir cuenta|registr|app|link|enlace)/i],
];

async function tg(env, metodo, datos) {
  const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${metodo}`, {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(datos),
  });
  return r.json();
}

function enviar(env, chat, texto, menu = true) {
  return tg(env, "sendMessage", {
    chat_id: chat, text: texto, parse_mode: "Markdown", disable_web_page_preview: true,
    ...(menu ? { reply_markup: MENU } : {}),
  });
}

async function resultados() {
  try {
    const s = await (await fetch(STATS, { cf: { cacheTtl: 600 } })).json();
    const f = (v, sig = true) => `${sig && v >= 0 ? "+" : ""}${Number(v).toFixed(2).replace(".", ",")} %`;
    return `📊 *Resultados* (Myfxbook, al ${s.fecha})\n\n• Últimos 7 días: *${f(s.semana)}*\n• Desde el inicio (${s.inicio}): *${f(s.total)}*\n• Caída máxima: *${f(s.dd, false)}*\n• Promedio mensual: *${f(s.mensual)}*\n\nCada domingo publico los de la semana en el [canal](${CANAL}).\n\n${AVISO}`;
  } catch (e) {
    return `📊 Los resultados de cada semana están en el [canal](${CANAL}).\n\n${AVISO}`;
  }
}

async function responder(env, clave, chat) {
  const texto = clave === "resultados" ? await resultados() : R[clave];
  return enviar(env, chat, texto, clave !== "humano");
}

async function secreto(env) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(env.BOT_TOKEN));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("").slice(0, 40);
}

async function manejar(env, u) {
  if (u.callback_query) {
    const q = u.callback_query;
    await tg(env, "answerCallbackQuery", { callback_query_id: q.id });
    if (q.message?.chat?.type === "private" && (R[q.data] !== undefined || q.data === "resultados")) {
      await responder(env, q.data, q.message.chat.id);
    }
    return;
  }
  const m = u.message;
  if (!m || m.chat.type !== "private") return; // solo chats privados con el bot
  const chat = m.chat.id;
  const texto = (m.text || m.caption || "").trim();
  const dueno = env.OWNER_ID && String(chat) === String(env.OWNER_ID);

  if (texto === "/miid") return enviar(env, chat, `Tu ID de Telegram es: \`${chat}\``, false);

  // Tú respondes a un mensaje reenviado -> el bot se lo manda a esa persona
  if (dueno && m.reply_to_message) {
    const id = (m.reply_to_message.text || "").match(/#id(\d+)/);
    if (id) {
      const r = await tg(env, "copyMessage", { chat_id: id[1], from_chat_id: chat, message_id: m.message_id });
      return enviar(env, chat, r.ok ? "✅ Respuesta enviada." : `❌ No se pudo enviar: ${r.description}`, false);
    }
  }
  if (dueno && !m.reply_to_message && texto.startsWith("/")) {
    return enviar(env, chat, "Para responder a alguien, toca *Responder* sobre su mensaje reenviado y escribe.", false);
  }

  if (!texto || /^\/(start|menu|ayuda|help)\b/i.test(texto) || /^(hola|buenas|buenos|hi|hello|info)\b/i.test(texto)) {
    return enviar(env, chat, R.inicio);
  }
  for (const [clave, re] of CLAVES) {
    if (re.test(texto)) return responder(env, clave, chat);
  }
  // No entendí -> reenviar a una persona
  if (env.OWNER_ID) {
    const de = m.from || {};
    const nombre = [de.first_name, de.last_name].filter(Boolean).join(" ");
    await tg(env, "sendMessage", {
      chat_id: env.OWNER_ID,
      text: `📩 Pregunta de ${nombre}${de.username ? " (@" + de.username + ")" : ""} #id${chat}\n\n${texto}\n\n↩️ Toca Responder sobre este mensaje para contestarle.`,
    });
  }
  return enviar(env, chat, R.pasado);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/setup") {
      const r = await tg(env, "setWebhook", {
        url: `${url.origin}/webhook`, secret_token: await secreto(env),
        allowed_updates: ["message", "callback_query"], drop_pending_updates: true,
      });
      await tg(env, "setMyCommands", { commands: [
        { command: "start", description: "Ver el menú" }, { command: "menu", description: "Preguntas frecuentes" }] });
      await tg(env, "setMyDescription", { description:
        `Respuestas sobre ${NOMBRE}: cómo copiar en Axi, comisión, riesgos y resultados. Toca Iniciar.` });
      return new Response(r.ok ? "Listo: el bot ya responde." : `Error: ${JSON.stringify(r)}`,
        { headers: { "content-type": "text/plain; charset=utf-8" } });
    }
    if (url.pathname === "/webhook" && req.method === "POST") {
      if (req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== await secreto(env)) {
        return new Response("no", { status: 403 });
      }
      try { await manejar(env, await req.json()); } catch (e) { console.log(e); }
      return new Response("ok");
    }
    return new Response("AT Algo bot", { status: 200 });
  },
};
