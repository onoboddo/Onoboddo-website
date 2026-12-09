(function () {
  'use strict';

  // Mobile menu
  var menuBtn = document.querySelector('.menu-btn');
  var nav = document.getElementById('nav');
  if (menuBtn && nav) {
    menuBtn.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Count-up numbers on the home page
  var locale = document.documentElement.lang === 'bn' ? 'bn-BD' : 'en-US';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.querySelectorAll('[data-count]').forEach(function (el) {
    var target = parseInt(el.getAttribute('data-count'), 10) || 0;
    if (reduce || target < 5) { el.textContent = target.toLocaleString(locale); return; }
    var start = null;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / 900, 1);
      el.textContent = Math.round(target * p).toLocaleString(locale);
      if (p < 1) window.requestAnimationFrame(step);
    }
    window.requestAnimationFrame(step);
  });

  // AI assistant
  var chat = document.getElementById('chat');
  var openBtn = document.querySelector('.chat-open');
  if (!chat || !openBtn) return;
  var log = chat.querySelector('.chat-log');
  var form = chat.querySelector('.chat-form');
  var input = document.getElementById('chat-q');
  var token = document.querySelector('meta[name=csrf-token]').content;

  function toggle(show) {
    chat.hidden = !show;
    openBtn.setAttribute('aria-expanded', show ? 'true' : 'false');
    if (show) input.focus();
  }
  openBtn.addEventListener('click', function () { toggle(chat.hidden); });
  chat.querySelector('.chat-close').addEventListener('click', function () { toggle(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !chat.hidden) toggle(false); });

  function add(cls, text, sources) {
    var p = document.createElement('p');
    p.className = cls;
    p.textContent = text;
    if (sources && sources.length) {
      var s = document.createElement('span');
      s.className = 'src';
      sources.slice(0, 3).forEach(function (x) {
        var a = document.createElement('a');
        a.href = x.url;
        a.textContent = x.title;
        s.appendChild(a);
      });
      p.appendChild(s);
    }
    log.appendChild(p);
    log.scrollTop = log.scrollHeight;
    return p;
  }

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var q = input.value.trim();
    if (!q) return;
    add('me', q);
    input.value = '';
    var wait = add('bot', '...');
    fetch('/api/assistant', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': token },
      body: JSON.stringify({ question: q })
    })
      .then(function (r) { return r.json(); })
      .then(function (d) { wait.remove(); add('bot', d.answer, d.sources); })
      .catch(function () { wait.textContent = chat.dataset.error; });
  });
})();
