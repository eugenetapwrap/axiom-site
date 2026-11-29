// Cloudflare Pages Functions: выбор языка при первом заходе (29.11).
// Работает только на страницах без языкового префикса (список в public/_routes.json):
// главная / (английская) и /guide, /privacy, /refund, /terms (русские).
// Адреса с префиксом (/ru/, /id/, /en/…) не трогаем: это явная ссылка или выбор человека.
//
// Порядок:
// 1. Человек сам выбрал язык в переключателе: cookie nota_lang (ставит скрипт в Base.astro).
// 2. Язык телефона или браузера (Accept-Language), по порядку предпочтения.
// 3. Если ни один язык из списка не подошёл: страна. СНГ — русский, остальные — английский.
//    Индонезию по стране не включаем: русскоязычные владельцы на Бали тоже заходят из Индонезии.
// Поисковые роботы и превью ссылок не перенаправляем: они должны видеть ту страницу, которую открыли.

const LEGAL = ['guide', 'privacy', 'refund', 'terms'];
const PAGES = {
  '/': { own: 'en', to: { ru: '/ru/', id: '/id/' } },
  ...Object.fromEntries(LEGAL.map((p) => [`/${p}`, { own: 'ru', to: { en: `/en/${p}`, id: `/id/${p}` } }])),
};

const BY_LANG = {
  ru: 'ru', be: 'ru', kk: 'ru', ky: 'ru', uz: 'ru', tg: 'ru',
  id: 'id', in: 'id', jv: 'id', su: 'id',
  en: 'en',
};
const RU_COUNTRIES = new Set(['RU', 'BY', 'KZ', 'KG', 'UZ', 'TJ']);
// Только роботы и превью ссылок. Встроенный браузер Telegram (Telegram-Android/…) — это человек, его перенаправляем.
const BOT = /googlebot|bingbot|yandexbot|yandex\.com\/bots|duckduckbot|baiduspider|applebot|petalbot|ahrefsbot|semrushbot|mj12bot|slurp|crawl|spider|facebookexternalhit|telegrambot|twitterbot|linkedinbot|discordbot|slackbot|whatsapp|vkshare|lighthouse|headlesschrome|\bbot\b/i;

export function pickLang(acceptLanguage, country) {
  const tags = (acceptLanguage || '')
    .split(',')
    .map((part, i) => {
      const [tag, ...params] = part.trim().split(';');
      const q = params.map((s) => s.trim()).find((s) => s.startsWith('q='));
      return { base: tag.trim().toLowerCase().split('-')[0], q: q ? parseFloat(q.slice(2)) : 1, i };
    })
    .filter((t) => t.base && t.base !== '*' && t.q > 0)
    .sort((a, b) => b.q - a.q || a.i - b.i);
  for (const t of tags) if (BY_LANG[t.base]) return BY_LANG[t.base];
  if (RU_COUNTRIES.has((country || '').toUpperCase())) return 'ru';
  return 'en';
}

export async function onRequest(context) {
  const { request } = context;
  if (request.method !== 'GET' && request.method !== 'HEAD') return context.next();

  const url = new URL(request.url);
  const path = url.pathname.length > 1 ? url.pathname.replace(/\/+$/, '') : '/';
  const page = PAGES[path];
  if (!page) return context.next();

  const ua = request.headers.get('User-Agent') || '';
  if (!ua || BOT.test(ua)) return context.next();

  const chosen = /(?:^|;\s*)nota_lang=(ru|en|id)\b/.exec(request.headers.get('Cookie') || '')?.[1];
  const lang = chosen || pickLang(request.headers.get('Accept-Language'), request.cf?.country || request.headers.get('CF-IPCountry'));
  const target = page.to[lang];
  if (lang === page.own || !target) return context.next();

  return new Response(null, {
    status: 302,
    headers: {
      Location: target + url.search,
      'Cache-Control': 'private, no-store',
      Vary: 'Accept-Language, Cookie',
    },
  });
}
