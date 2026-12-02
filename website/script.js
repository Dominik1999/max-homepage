/* 925law · Verhalten aller Seiten: Menü, Kontaktformular (Prüfung + Versand per fetch an /kontakt.php),
   Inhaltsverzeichnis der Unterseiten (mobil aufklappbar), aufklappbare Blöcke, Zeilenausgleich "Wie ich arbeite".
   Einzige Script-Datei der Website (die CSP erlaubt nur script-src 'self', keine Inline-Scripts).
   Wird direkt bearbeitet; danach python3 bearbeiten/build_site.py ausführen (neue ?v=-Prüfsumme). */
(function () {
  'use strict';

  // Bewegung reduzieren: dann Endzustände sofort setzen
  var still = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var calm = function () { return !!(still && still.matches); };
  // Element kurz in den Startzustand setzen und dann per Übergang einblenden (nur Klassen, CSP-tauglich)
  function reveal(el) {
    if (!el || calm()) return;
    el.classList.add('is-entering');
    el.getBoundingClientRect();
    var done = function () { el.classList.remove('is-entering'); };
    requestAnimationFrame(done);
    setTimeout(done, 60);   // Sicherheitsnetz, falls kein Frame kommt (z. B. Hintergrund-Tab)
  }

  // ---- Menü (details): schließt bei Linkklick, Klick außerhalb und Escape
  var menu = document.querySelector('.menu');
  if (menu) {
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) menu.open = false; });
    document.addEventListener('click', function (e) { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.open) { menu.open = false; menu.querySelector('summary').focus(); }
    });
    // Öffnen: Panel blendet ein; Schließen: sofort
    var panel = menu.querySelector('.menu-panel');
    menu.addEventListener('toggle', function () { if (menu.open) reveal(panel); });
    var mq = window.matchMedia('(min-width: 1200px)');
    var closeWide = function () { if (mq.matches) menu.open = false; };
    if (mq.addEventListener) mq.addEventListener('change', closeWide);
  }

  // ---- Formular
  var form = document.getElementById('contact-form');
  var status = document.getElementById('form-status');
  var thanks = document.getElementById('form-thanks');
  var T0 = Date.now();

  function showThanks(animate) {
    if (form) form.hidden = true;
    if (!thanks) return;
    thanks.hidden = false;
    thanks.setAttribute('tabindex', '-1');
    if (animate) reveal(thanks);
    try { thanks.focus({ preventScroll: true }); } catch (e) { thanks.focus(); }
    if (animate && thanks.scrollIntoView) thanks.scrollIntoView({ block: 'nearest', behavior: calm() ? 'auto' : 'smooth' });
  }
  // Fehlertext steht mit anklickbarer E-Mail-Adresse und Telefonnummer im HTML; hier nur einblenden
  function showError(animate) { if (status) { status.hidden = false; if (animate) reveal(status); } }

  // Rücksprung ohne JavaScript-Versand: kontakt.php leitet auf ?sent=1 bzw. ?error=… weiter
  try {
    if (/[?&]sent=1/.test(location.search)) {
      showThanks();
      history.replaceState(null, '', location.pathname + '#kontakt');
    } else if (/[?&]error=/.test(location.search)) {
      showError();
      history.replaceState(null, '', location.pathname + '#kontakt');
    }
  } catch (e) { /* ältere Browser: Seite bleibt, wie sie ist */ }

  if (form) {
    form.noValidate = true;   // mit JavaScript prüft das Script; ohne JavaScript prüft der Browser (required)
    var fields = form.querySelectorAll('input[required]:not([type=checkbox]), textarea[required]');
    var consent = form.querySelector('input[name=consent]');
    var check = function (el) {
      var ok = el.checkValidity();
      var wrap = el.closest('.field');
      var err = wrap && wrap.querySelector('.field-err');
      if (wrap) wrap.classList.toggle('is-invalid', !ok);
      if (err) { err.hidden = ok; }
      if (ok) { el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby'); }
      else { el.setAttribute('aria-invalid', 'true'); if (err) el.setAttribute('aria-describedby', err.id); }
      return ok;
    };
    var checkConsent = function () {
      var err = document.getElementById('f-consent-err');
      var ok = consent.checked;
      if (err) err.hidden = ok;
      if (ok) { consent.removeAttribute('aria-invalid'); consent.removeAttribute('aria-describedby'); }
      else { consent.setAttribute('aria-invalid', 'true'); consent.setAttribute('aria-describedby', 'f-consent-err'); }
      return ok;
    };
    fields.forEach(function (el) {
      el.addEventListener('blur', function () { if (el.value) check(el); });
      el.addEventListener('input', function () { if (el.getAttribute('aria-invalid')) check(el); });
    });
    if (consent) consent.addEventListener('change', function () { if (consent.getAttribute('aria-invalid')) checkConsent(); });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var first = null;
      fields.forEach(function (el) { if (!check(el) && !first) first = el; });
      if (consent && !checkConsent()) { if (!first) first = consent; }
      if (first) { first.focus(); return; }

      // Vorschau auf GitHub Pages: kein PHP, deshalb nur ein Hinweis statt Versand
      if (/\.github\.io$/.test(location.hostname)) {
        if (status) { status.textContent = form.getAttribute('data-preview') || ''; showError(true); }
        return;
      }

      var btn = form.querySelector('button[type=submit]');
      if (btn && btn.disabled) return;           // Doppelklick-Sperre
      if (btn) {
        btn.disabled = true;
        btn.dataset.label = btn.textContent;
        btn.textContent = btn.getAttribute('data-busy') || 'Wird gesendet …';
      }
      form.setAttribute('aria-busy', 'true');
      if (status) status.hidden = true;
      var restore = function () {
        form.removeAttribute('aria-busy');
        if (btn) { btn.textContent = btn.dataset.label; btn.disabled = false; }
      };
      var fd = new FormData(form);
      fd.append('fill_ms', String(Date.now() - T0));
      fetch(form.action, {
        method: 'POST', body: fd,
        headers: { 'Accept': 'application/json', 'X-Requested-With': 'XMLHttpRequest' }
      })
        .then(function (r) { return r.json().catch(function () { return { ok: r.ok }; }); })
        .then(function (res) {
          if (res && res.ok) { form.removeAttribute('aria-busy'); showThanks(true); }
          else { restore(); showError(true); }
        })
        .catch(function () { restore(); showError(true); });
    });
  }

  // ---- Unterseite: aktuellen Abschnitt im Inhaltsverzeichnis markieren
  var toc = document.querySelectorAll('.toc a');
  if (toc.length && 'IntersectionObserver' in window) {
    var map = {};
    toc.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting && map[en.target.id]) {
          toc.forEach(function (a) { a.classList.remove('is-current'); a.removeAttribute('aria-current'); });
          map[en.target.id].classList.add('is-current');
          map[en.target.id].setAttribute('aria-current', 'location');
        }
      });
    }, { rootMargin: '-30% 0px -60% 0px' });
    Object.keys(map).forEach(function (id) { var s = document.getElementById(id); if (s) io.observe(s); });
  }

  // ---- Startseite: aktiven Abschnitt in der Navigation markieren (Hauptmenü und mobiles Menü)
  var navLinks = document.querySelectorAll('.nav a[href^="#"], .menu-panel nav a[href^="#"]');
  if (navLinks.length && 'IntersectionObserver' in window) {
    var byId = {};
    navLinks.forEach(function (a) {
      var id = a.getAttribute('href').slice(1);
      (byId[id] = byId[id] || []).push(a);
    });
    var mark = function (id) {
      navLinks.forEach(function (a) { a.classList.remove('is-current'); a.removeAttribute('aria-current'); });
      (byId[id] || []).forEach(function (a) { a.classList.add('is-current'); a.setAttribute('aria-current', 'location'); });
    };
    var nio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) mark(en.target.id); });
    }, { rootMargin: '-30% 0px -60% 0px' });
    Object.keys(byId).forEach(function (id) { var sec = document.getElementById(id); if (sec) nio.observe(sec); });
  }

  // ---- Aufklappbare Blöcke (.m-collapse): mobil zu, ab 768px offen und nicht zuklappbar.
  //      data-mobile-open: auch mobil offen (z. B. die Kündigungsfrist).
  var wide = window.matchMedia ? window.matchMedia('(min-width: 768px)') : null;
  var mcs = document.querySelectorAll('details.m-collapse');
  var syncMc = function () {
    mcs.forEach(function (d) {
      var sum = d.querySelector('summary');
      if (wide && wide.matches) { d.open = true; sum.setAttribute('tabindex', '-1'); }
      else { d.open = d.hasAttribute('data-mobile-open'); sum.removeAttribute('tabindex'); }
    });
  };
  mcs.forEach(function (d) {
    d.querySelector('summary').addEventListener('click', function (e) { if (wide && wide.matches) e.preventDefault(); });
  });

  // ---- Inhaltsverzeichnis der Unterseiten (details.toc-box): mobil zu und aufklappbar,
  //      ab 1100px offen in der Seitenleiste und nicht zuklappbar. Nach Linkklick mobil wieder zu.
  var tocWide = window.matchMedia ? window.matchMedia('(min-width: 1100px)') : null;
  var tocs = document.querySelectorAll('details.toc-box');
  var syncToc = function () {
    tocs.forEach(function (d) {
      var sum = d.querySelector('summary');
      if (tocWide && tocWide.matches) { d.open = true; sum.setAttribute('tabindex', '-1'); }
      else { d.open = false; sum.removeAttribute('tabindex'); }
    });
  };
  tocs.forEach(function (d) {
    d.querySelector('summary').addEventListener('click', function (e) { if (tocWide && tocWide.matches) e.preventDefault(); });
    d.addEventListener('click', function (e) { if (!(tocWide && tocWide.matches) && e.target.closest('a')) d.open = false; });
  });
  syncToc();
  if (tocWide && tocWide.addEventListener) tocWide.addEventListener('change', syncToc);

  // ---- Typische Situationen: Überschriften je Zeile (2 Spalten) auf gleiche Höhe bringen
  // (gilt auch für die zwei Spalten in "Warum 925law")
  var headGroups = [document.querySelectorAll('.reasons h3')];  // Situationen: Höhe je Karte (keine Leerzeile unter einzeiligen Titeln)
  var equalise = function () {
    headGroups.forEach(function (heads) {
      heads.forEach(function (h) { h.style.minHeight = ''; });
      if (!(wide && wide.matches)) return;
      for (var i = 0; i < heads.length; i += 2) {
        var a = heads[i], b = heads[i + 1];
        if (!b) break;
        var hgt = Math.max(a.offsetHeight, b.offsetHeight);
        a.style.minHeight = hgt + 'px'; b.style.minHeight = hgt + 'px';
      }
    });
  };

  var onChange = function () { syncMc(); equalise(); };
  onChange();
  if (wide && wide.addEventListener) wide.addEventListener('change', onChange);
  var rt;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(equalise, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(equalise);
})();
