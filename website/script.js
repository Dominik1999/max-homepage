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

  // ---- Mobil (bis 767px): ruhigere Seiten durch Aufklappen, ohne Inhalt zu entfernen.
  //      Das Script setzt nur Klassen und Buttons; versteckt wird ausschließlich per CSS in
  //      @media (max-width: 767px). Ab 768px (und ohne JavaScript) sieht alles aus wie bisher.
  var EN = /^en/i.test(document.documentElement.lang || '');
  var T = EN
    ? { firm: 'Languages, admission, address', covers: 'What this covers', more: 'more situations', bill: 'How I bill after that',
        read: 'Read more', glance: 'At a glance' }
    : { firm: 'Sprachen, Zulassung, Adresse', covers: 'Was dazu gehört', more: 'weitere Situationen', bill: 'Wie ich danach abrechne',
        read: 'Weiterlesen', glance: 'Auf einen Blick' };
  var small = window.matchMedia ? window.matchMedia('(max-width: 767px)') : null;
  var uid = 0;
  var idOf = function (el) { if (!el.id) el.id = 'mf-' + (++uid); return el.id; };
  var groups = [];

  // Gruppe: root (bekommt is-folded), bodies (bekommen is-hidden), Button (aria-expanded)
  function Group(root, bodies, btn) {
    this.root = root; this.bodies = bodies; this.btn = btn; this.open = false;
    root.classList.add('m-fold', 'is-folded');
    bodies.forEach(function (b) { b.classList.add('m-fold-body', 'is-hidden'); b.mfGroup = this; }, this);
    root.mfGroup = this;
    groups.push(this);
  }
  Group.prototype.set = function (open) {
    this.open = open;
    this.root.classList.toggle('is-folded', !open);
    this.bodies.forEach(function (b) { b.classList.toggle('is-hidden', !open); });
    if (this.btn) this.btn.setAttribute('aria-expanded', String(open));
  };
  function moreBtn(label, controls) {
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'm-more';
    b.setAttribute('aria-expanded', 'false');
    b.setAttribute('aria-controls', controls.map(idOf).join(' '));
    b.textContent = label;
    return b;
  }
  function fold(root, bodies, label, place) {
    bodies = bodies.filter(Boolean);
    if (!root || !bodies.length) return null;
    var btn = moreBtn(label, bodies);
    place(btn);
    var g = new Group(root, bodies, btn);
    btn.addEventListener('click', function () { g.set(!g.open); });
    return g;
  }

  // Startseite: Steckbrief kompakt (Foto, Name, Satz); Stempel, Gebiete und Fakten aufklappbar
  var cert = document.querySelector('.certificate');
  if (cert) {
    var person = cert.querySelector('.cert-person');
    fold(cert, [cert.querySelector('.cert-lines'), cert.querySelector('.cert-head')],
      T.firm, function (b) { b.classList.add('m-more-cert'); person.after(b); });
  }
  // Startseite: Rechtsgebiete mit Einleitung und Links; die Liste der Leistungen aufklappbar
  document.querySelectorAll('.pillar').forEach(function (p) {
    var list = p.querySelector('.pillar-list');
    if (list) fold(p, [list], T.covers, function (b) { list.before(b); });
  });
  // Startseite: die ersten vier Situationen, die übrigen aufklappbar
  var caseList = document.querySelector('.sec .cases');
  if (caseList) {
    var rest = Array.prototype.slice.call(caseList.children, 4);
    if (rest.length) fold(caseList, rest, rest.length + ' ' + T.more, function (b) { b.classList.add('m-more-cases'); caseList.after(b); });
  }
  // Startseite: Kostenkasten mit Preis; Abrechnung danach aufklappbar
  var feeInfo = document.querySelector('.sec .fees .fee-info');
  if (feeInfo) fold(feeInfo.parentNode, [feeInfo], T.bill, function (b) { b.classList.add('m-more-fee'); feeInfo.before(b); });

  // Unterseiten: lange Einleitung im Kopf auf vier Zeilen, "Auf einen Blick" aufklappbar
  var lead = document.querySelector('.area-hero:not(.article-hero) .hero-lead');
  if (lead && lead.textContent.length > 260) {
    var lg = new Group(lead, [], null);
    var lb = moreBtn(T.read, [lead]);
    lb.classList.add('m-more-read');
    lead.after(lb);
    lg.btn = lb;
    lb.addEventListener('click', function () {
      lg.set(!lg.open);
      lead.setAttribute('tabindex', '-1');
      try { lead.focus({ preventScroll: true }); } catch (e) { lead.focus(); }
    });
  }
  var glance = document.querySelector('.area-hero .glance');
  if (glance) fold(glance.parentNode, [glance], T.glance, function (b) { b.classList.add('m-more-glance'); glance.before(b); });

  // Unterseiten und Artikel: jeder Abschnitt als Zeile mit Überschrift (Button) und zwei Zeilen Vorschau
  var accs = [];
  document.querySelectorAll('.area-main > section').forEach(function (sec) {
    var h = sec.querySelector(':scope > h2');
    if (!h || sec.id === 'fragen' || sec.id === 'faq' || sec.querySelector(':scope > .faq')) return;
    var bodies = [], teaser = null;
    Array.prototype.forEach.call(sec.children, function (c, i) {
      if (c === h) return;
      if (!teaser && !bodies.length && c.classList.contains('prose') && c.firstElementChild && c.firstElementChild.tagName === 'P') {
        teaser = c.firstElementChild;
        teaser.classList.add('m-teaser');
        Array.prototype.slice.call(c.children, 1).forEach(function (x) { bodies.push(x); });
      } else if (c.classList.contains('fees')) {
        // Preis und Anfrage-Link bleiben sichtbar; nur die Erläuterung daneben ist aufklappbar
        var fi = c.querySelector('.fee-info');
        if (fi) fold(c, [fi], T.bill, function (b) { b.classList.add('m-more-fee'); fi.before(b); });
      } else bodies.push(c);
    });
    if (!bodies.length && !teaser) return;
    var g = new Group(sec, bodies, null);
    g.head = h; g.teaser = teaser;
    sec.classList.add('m-acc');
    if (sec.hasAttribute('data-mobile-open')) g.set(true);
    accs.push(g);
  });
  if (accs.length) document.documentElement.classList.add('m-acc-on');
  // Überschrift nur mobil in einen Button verpacken (Desktop: normale Überschrift)
  var syncAcc = function () {
    var on = !!(small && small.matches);
    accs.forEach(function (g) {
      var btn = g.head.querySelector(':scope > .m-acc-btn');
      if (on && !btn) {
        btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'm-acc-btn';
        while (g.head.firstChild) btn.appendChild(g.head.firstChild);
        g.head.appendChild(btn);
        btn.setAttribute('aria-controls', (g.teaser ? [g.teaser] : []).concat(g.bodies).map(idOf).join(' '));
        btn.addEventListener('click', function () { g.set(!g.open); });
        g.btn = btn;
        btn.setAttribute('aria-expanded', String(g.open));
      } else if (!on && btn) {
        while (btn.firstChild) g.head.insertBefore(btn.firstChild, btn);
        btn.remove();
        g.btn = null;
      }
    });
  };
  syncAcc();
  if (small && small.addEventListener) small.addEventListener('change', syncAcc);

  // Sprungziele (Links mit #…, Adresse mit #…) in zugeklappten Bereichen vorher aufklappen
  var openFor = function (el) {
    for (var n = el; n && n !== document.body; n = n.parentElement) {
      if (n.mfGroup && !n.mfGroup.open && (n.classList.contains('m-fold-body') || n.classList.contains('m-acc'))) n.mfGroup.set(true);
    }
  };
  var openHash = function () {
    var id = decodeURIComponent((location.hash || '').slice(1));
    var el = id && document.getElementById(id);
    if (el) openFor(el);
  };
  openHash();
  window.addEventListener('hashchange', openHash);
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || a.pathname !== location.pathname) return;
    var el = document.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (el) openFor(el);
  });
})();
