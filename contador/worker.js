// Contador de visitas y clics de las páginas (Cloudflare Worker + KV "CLICS").
//   /c?k=amz:B0XXXX      -> suma 1 al contador de hoy (lo llaman las páginas con sendBeacon)
//   /resumen?dias=7      -> totales de los últimos N días (lo lee el reporte semanal)
const PERMITIDO = /^(amz|etsy|axi|tg|visita):[\w.-]{1,40}$/;

function hoy(offset = 0) {
  const d = new Date(Date.now() - 5 * 3600e3 - offset * 86400e3); // hora de Nueva York
  return d.toISOString().slice(0, 10);
}

const CORS = { "access-control-allow-origin": "*", "content-type": "application/json" };

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/c") {
      const k = url.searchParams.get("k") || "";
      if (PERMITIDO.test(k)) {
        const clave = `${hoy()}|${k}`;
        const n = parseInt((await env.CLICS.get(clave)) || "0", 10) + 1;
        await env.CLICS.put(clave, String(n), { expirationTtl: 400 * 86400 });
      }
      return new Response(null, { status: 204, headers: CORS });
    }
    if (url.pathname === "/resumen") {
      const dias = Math.min(parseInt(url.searchParams.get("dias") || "7", 10), 60);
      const total = {};
      for (let i = 0; i < dias; i++) {
        let cursor;
        do {
          const r = await env.CLICS.list({ prefix: `${hoy(i)}|`, cursor });
          for (const key of r.keys) {
            const k = key.name.split("|")[1];
            total[k] = (total[k] || 0) + parseInt((await env.CLICS.get(key.name)) || "0", 10);
          }
          cursor = r.list_complete ? null : r.cursor;
        } while (cursor);
      }
      return new Response(JSON.stringify({ desde: hoy(dias - 1), hasta: hoy(), total }), { headers: CORS });
    }
    return new Response("ok", { headers: CORS });
  },
};
