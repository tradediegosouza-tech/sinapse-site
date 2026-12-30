// Tudo o que muda sem mexer na página.
window.SINAPSE = {
  PIXEL: "1715800203298037",
  // true = com aviso: o pixel só carrega depois do aceite (decisão do dono, 2026-12-27)
  AVISO_COOKIES: true,
  // O pixel só pode carregar nestes endereços. No rascunho local ele nunca dispara.
  DOMINIOS: ["aisinapse.com.br", "www.aisinapse.com.br"],
  PAGINA: "exemplos-e-planos",
  // Chat da Lívia. Desligado por enquanto.
  CHAT_LIGADO: false,
  CHAT: "https://n8n.produtodesaude.com.br/webhook/sinapse-chat",
  DIAS_ORIGEM: 30,
  REPASSAR: ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "fbclid", "gclid"]
};
