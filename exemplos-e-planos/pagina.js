(function () {
  var C = window.SINAPSE, d = document;
  var ler = function (k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } };
  var gravar = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };

  // 1. Origem do anúncio: leva para os 3 checkouts. Só fica guardada (30 dias) depois do aceite
  var p = new URLSearchParams(location.search), nova = {};
  C.REPASSAR.forEach(function (k) { if (p.get(k)) nova[k] = p.get(k); });
  var o = ler("origem_visita");
  if (Object.keys(nova).length) { o = { dados: nova, em: Date.now() }; if (ler("consentimento") === "aceito") gravar("origem_visita", o); }
  if (o && Date.now() - o.em > C.DIAS_ORIGEM * 864e5) o = null;
  d.querySelectorAll("a[data-plano]").forEach(function (a) {
    var u = new URL(a.href);
    if (o) Object.keys(o.dados).forEach(function (k) { u.searchParams.set(k, o.dados[k]); });
    a.href = u.toString();
    a.addEventListener("click", function () {
      rastreia("InitiateCheckout", { content_name: a.dataset.plano, value: +a.dataset.valor, currency: "BRL" });
    });
  });

  // 2. Pixel: só no domínio oficial e só depois da decisão sobre o aviso de cookies
  var id = "ev-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 8);
  var n_ev = 0, planosVistos = false;
  function rastreia(ev, extra) { if (window.fbq) window.fbq("track", ev, extra || {}, { eventID: id + "-" + ev + "-" + (++n_ev) }); }
  function ligaPixel() {
    if (window.fbq || C.DOMINIOS.indexOf(location.hostname) < 0) return;
    var n = window.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
    window._fbq = n; n.push = n; n.loaded = true; n.version = "2.0"; n.queue = [];
    var s = d.createElement("script"); s.async = true; s.src = "https://connect.facebook.net/en_US/fbevents.js";
    d.head.appendChild(s);
    window.fbq("init", C.PIXEL); rastreia("PageView");
    if (planosVistos) rastreia("ViewContent", { content_name: "planos" });
  }
  if (C.AVISO_COOKIES === false || (C.AVISO_COOKIES === true && ler("consentimento") === "aceito")) ligaPixel();
  var aviso = d.getElementById("cookies"), rever = d.getElementById("rever");
  if (C.AVISO_COOKIES === true && !ler("consentimento")) aviso.hidden = false;
  rever.hidden = C.AVISO_COOKIES !== true;
  rever.addEventListener("click", function () { aviso.hidden = false; aviso.querySelector("button").focus(); });
  aviso.querySelectorAll("[data-aceite]").forEach(function (b) {
    b.addEventListener("click", function () {
      gravar("consentimento", b.dataset.aceite); aviso.hidden = true;
      if (b.dataset.aceite === "aceito") { if (o) gravar("origem_visita", o); ligaPixel(); return; }
      try { localStorage.removeItem("origem_visita"); } catch (e) {}
      if (window.fbq) location.reload(); // tira o pixel que já estava ligado
    });
  });

  // 3. ViewContent quando os planos entram na tela
  var alvo = d.getElementById("planos");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (e) {
      if (e[0].isIntersecting) { planosVistos = true; rastreia("ViewContent", { content_name: "planos" }); io.disconnect(); }
    }, { rootMargin: "0px 0px -35% 0px" });
    io.observe(alvo);
    // O desenho da agenda só se mexe quando está na tela
    var ag = d.querySelector(".agenda");
    new IntersectionObserver(function (e) { ag.classList.toggle("viva", e[0].isIntersecting); }).observe(ag);
  }

  // 4. Reel de exemplo: carrega e toca só no toque
  d.querySelectorAll(".fone").forEach(function (f) {
    var v = f.querySelector("video"), b = f.querySelector("button");
    b.addEventListener("click", function () { d.querySelectorAll(".fone video").forEach(function (x) { if (x !== v) x.pause(); }); b.hidden = true; v.controls = true; v.play(); v.focus(); });
  });

  // 5. Completa: o botão abre o WhatsApp da Sinapse com a mensagem pronta
  d.querySelectorAll("[data-reuniao],[data-duvida]").forEach(function (a) { a.addEventListener("click", function () { rastreia("Contact", { content_name: a.hasAttribute("data-reuniao") ? "Completa" : "Duvida" }); }); });

  // 6. Chat da Lívia. No rascunho não envia nada: só responde no site oficial e com CHAT_LIGADO
  var $ = function (i) { return d.getElementById(i); }, abre = $("chatAbre"), cx = $("chat"), log = $("chatLog"), fm = $("chatForm"), tx = $("chatTexto");
  var vivo = C.CHAT_LIGADO && C.DOMINIOS.indexOf(location.hostname) >= 0, ocupado = false;
  abre.hidden = !C.CHAT_LIGADO; // desligado: o botão não aparece, e a dúvida vai para o Direct
  var sid = "s" + Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  function fala(t, q) { var m = d.createElement("p"); m.className = "msg " + q; m.textContent = t; log.appendChild(m); log.scrollTop = log.scrollHeight; return m; }
  function direct() { var a = d.createElement("a"); a.className = "btn"; a.href = "https://ig.me/m/ai.sinapse"; a.target = "_blank"; a.rel = "noopener"; a.textContent = "Falar com o Diego"; log.appendChild(a); log.scrollTop = log.scrollHeight; }
  function mostra(v) { cx.hidden = !v; abre.hidden = v; abre.setAttribute("aria-expanded", String(v)); if (v) { if (!log.children.length) fala("Oi! Sou a Lívia, assistente de IA da Sinapse. Qual é a sua dúvida?", "ela"); tx.focus(); } else abre.focus(); }
  abre.addEventListener("click", function () { mostra(true); });
  $("chatFecha").addEventListener("click", function () { mostra(false); });
  d.addEventListener("keydown", function (e) { if (e.key === "Escape" && !cx.hidden) mostra(false); });
  function envia(t) {
    t = String(t || "").trim(); if (!t || ocupado) return;
    $("chatDicas").hidden = true; tx.value = ""; fala(t, "eu");
    if (!vivo) { fala("Rascunho: aqui a Lívia vai responder quando a página for ao ar. Nada foi enviado.", "ela"); return; }
    ocupado = true; var esp = fala("Escrevendo...", "ela");
    fetch(C.CHAT, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sid: sid, texto: t, origem: "chat " + C.PAGINA }) })
      .then(function (r) { return r.json(); })
      .then(function (j) { esp.remove(); if (!j || !j.ok) throw 0; fala(j.resposta, "ela"); if (j.whatsapp) direct(); })
      .catch(function () { esp.remove(); fala("Não consegui responder agora. Fale com o Diego:", "ela"); direct(); })
      .then(function () { ocupado = false; });
  }
  fm.addEventListener("submit", function (e) { e.preventDefault(); envia(tx.value); });
  $("chatDicas").addEventListener("click", function (e) { if (e.target.tagName === "BUTTON") envia(e.target.textContent); });
})();
