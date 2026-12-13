// Cuenta visitas y clics (sin cookies ni datos personales)
(function () {
  var C = "https://contador.rcmstats.workers.dev/c?k=";
  var s = document.currentScript, pag = (s && s.dataset.p) || "pagina";
  function enviar(k) { try { navigator.sendBeacon ? navigator.sendBeacon(C + encodeURIComponent(k)) : fetch(C + encodeURIComponent(k), { mode: "no-cors", keepalive: true }); } catch (e) {} }
  function clave(h) {
    var m;
    if ((m = h.match(/amazon\.[^/]+\/(?:.*\/)?dp\/([A-Z0-9]{10})/))) return "amz:" + m[1];
    if ((m = h.match(/etsy\.com\/listing\/(\d+)/))) return "etsy:" + m[1];
    if (/axi\.com\/.*live-account/.test(h)) return "axi:abrir";
    if (/onelink\.me/.test(h)) return "axi:copiar";
    if (/t\.me\/ATAlgoTradingbot/i.test(h)) return "tg:bot";
    if (/t\.me\/ATAlgoTrading/i.test(h)) return "tg:canal";
    return null;
  }
  enviar("visita:" + pag);
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[href]");
    var k = a && clave(a.href);
    if (k) enviar(k);
  }, true);
})();
