/* Planeta Ladariya: баннер согласия на аналитику и загрузка Яндекс.Метрики только после согласия */
(function () {
  var KEY = 'pl_consent_analytics';
  var COUNTER_ID = 112808220;
  var MAX_AGE = 365 * 24 * 60 * 60 * 1000;

  function readChoice() {
    try {
      var d = JSON.parse(localStorage.getItem(KEY));
      if (d && (d.v === 'granted' || d.v === 'denied') && Date.now() - d.t < MAX_AGE) return d.v;
    } catch (e) {}
    return null;
  }
  function saveChoice(v) {
    try { localStorage.setItem(KEY, JSON.stringify({ v: v, t: Date.now() })); } catch (e) {}
  }
  function clearYmCookies() {
    var host = location.hostname.split('.');
    var domains = ['', location.hostname];
    if (host.length > 1) domains.push('.' + host.slice(-2).join('.'));
    document.cookie.split(';').forEach(function (c) {
      var name = c.split('=')[0].trim();
      if (name.indexOf('_ym') === 0) {
        domains.forEach(function (d) {
          document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
        });
      }
    });
  }
  function loadMetrika() {
    if (window.__plMetrikaLoaded) return;
    window.__plMetrikaLoaded = true;
    (function (m, e, t, r, i, k, a) {
      m[i] = m[i] || function () { (m[i].a = m[i].a || []).push(arguments); };
      m[i].l = 1 * new Date();
      for (var j = 0; j < document.scripts.length; j++) { if (document.scripts[j].src === r) { return; } }
      k = e.createElement(t); a = e.getElementsByTagName(t)[0]; k.async = 1; k.src = r; a.parentNode.insertBefore(k, a);
    })(window, document, 'script', 'https://mc.yandex.ru/metrika/tag.js?id=' + COUNTER_ID, 'ym');
    window.ym(COUNTER_ID, 'init', { ssr: true, webvisor: true, clickmap: true, trackLinks: true, accurateTrackBounce: true, referrer: document.referrer, url: location.href });
  }

  var banner = null;
  function closeBanner() { if (banner && banner.parentNode) banner.parentNode.removeChild(banner); banner = null; }
  function choose(v) {
    var wasLoaded = !!window.__plMetrikaLoaded;
    saveChoice(v);
    closeBanner();
    if (v === 'granted') { loadMetrika(); }
    else { clearYmCookies(); if (wasLoaded) { location.reload(); } }
  }
  function showBanner() {
    if (banner) return;
    banner = document.createElement('div');
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-label', 'Согласие на cookie и аналитику');
    banner.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99999;background:#fff;color:#1d2a24;border-top:1px solid #cfd8d1;box-shadow:0 -4px 16px rgba(0,0,0,.08);padding:14px 16px calc(14px + env(safe-area-inset-bottom,0px));font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif';
    banner.innerHTML =
      '<div style="max-width:960px;margin:0 auto;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:space-between">' +
      '<p style="margin:0;flex:1 1 380px">Мы используем cookie и Яндекс.Метрику (включая «Вебвизор»), чтобы понимать, какие материалы полезны. Без вашего согласия счётчик не загружается. ' +
      '<a href="/soglasie.html" style="color:#2f5d50">Согласие</a> · <a href="/privacy-policy.html" style="color:#2f5d50">Политика</a></p>' +
      '<div style="display:flex;gap:8px;flex:0 0 auto">' +
      '<button type="button" data-pl="denied" style="padding:9px 16px;border:1px solid #2f5d50;background:#fff;color:#2f5d50;border-radius:8px;font:inherit;cursor:pointer">Отклонить</button>' +
      '<button type="button" data-pl="granted" style="padding:9px 16px;border:1px solid #2f5d50;background:#2f5d50;color:#fff;border-radius:8px;font:inherit;cursor:pointer">Принять</button>' +
      '</div></div>';
    banner.addEventListener('click', function (ev) {
      var v = ev.target && ev.target.getAttribute && ev.target.getAttribute('data-pl');
      if (v) choose(v);
    });
    document.body.appendChild(banner);
  }
  function addFooterLinks() {
    var f = document.querySelector('footer .wrap') || document.querySelector('footer');
    if (!f || f.querySelector('[data-pl-links]')) return;
    var s = document.createElement('span');
    s.setAttribute('data-pl-links', '1');
    s.style.cssText = 'display:inline-flex;flex-wrap:wrap;gap:12px';
    s.innerHTML = '<a href="/privacy-policy.html">Политика</a><a href="/soglasie.html">Согласие</a><a href="#" data-pl-settings="1">Настройки cookie</a>';
    s.addEventListener('click', function (ev) {
      if (ev.target && ev.target.getAttribute && ev.target.getAttribute('data-pl-settings')) { ev.preventDefault(); showBanner(); }
    });
    f.appendChild(s);
  }
  function init() {
    addFooterLinks();
    var c = readChoice();
    if (c === 'granted') loadMetrika();
    else if (c === null) showBanner();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
