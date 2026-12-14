/* 925law · Verhalten aller Seiten: Menü, Kontaktformular (Prüfung + Versand per fetch an /kontakt.php),
   Inhaltsverzeichnis der Unterseiten (mobil aufklappbar), aufklappbare Blöcke, Zeilenausgleich "Wie ich arbeite".
   Einzige Script-Datei der Website (die CSP erlaubt nur script-src 'self', keine Inline-Scripts).
   Wird direkt bearbeitet; danach python3 bearbeiten/build_site.py ausführen (neue ?v=-Prüfsumme). */
(function () {
  'use strict';

  // Alte Anker der früheren, langen Startseite (Lesezeichen, geteilte Links): auf die neue Stelle umleiten.
  // „Typische Situationen“ gibt es am Desktop weiter auf der Startseite; umgeleitet wird sie nur in der Mobil-Darstellung.
  (function () {
    var mq = window.matchMedia ? window.matchMedia('screen and (max-width: 767px), screen and (pointer: coarse) and (max-height: 500px)') : null;
    var small = !!(mq && mq.matches);
    var moved = {
      '/de/': { situationen: small && '#rechtsgebiete', warum: '/de/ueber-mich.html#warum' },
      '/': { situations: small && '#practice-areas', why: '/about.html#why', 'new-to-germany': '/employment-law-employees.html#from-abroad' }
    };
    var m = moved[location.pathname.replace(/index\.html$/, '')];
    var to = m && m[(location.hash || '').slice(1)];
    if (to) location.replace(to);
  })();

  // Bewegung reduzieren: dann Endzustände sofort setzen
  var still = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var calm = function () { return !!(still && still.matches); };
  // Mobil-Darstellung (Akkordeon): schmale Bildschirme und Telefone im Querformat.
  // Dieselbe Bedingung steht in site.css (@media screen and (max-width: 767px), screen and (pointer: coarse) and (max-height: 500px)).
  var small = window.matchMedia ? window.matchMedia('(max-width: 767px), (pointer: coarse) and (max-height: 500px)') : null;
  var isSmall = function () { return !!(small && small.matches); };
  var onSmall = function (fn) {
    if (!small) return;
    if (small.addEventListener) small.addEventListener('change', fn); else if (small.addListener) small.addListener(fn);
  };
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
    // Klick in die abgedunkelte Fläche schließt nur das Menü (löst darunter nichts aus)
    document.addEventListener('click', function (e) {
      if (!menu.open || menu.contains(e.target)) return;
      menu.open = false;
      if (!e.target.closest('.masthead')) { e.preventDefault(); e.stopPropagation(); }
    }, true);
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
  // Fehlertext steht mit anklickbarer E-Mail-Adresse und Telefonnummer im HTML; hier nur einblenden.
  // Ausnahme: zu lange Eingabe (Server meldet „length“) bekommt einen eigenen, verständlichen Text (data-length).
  var statusHtml = status ? status.innerHTML : '';
  function showError(animate, code) {
    if (!status) return;
    var len = form && form.getAttribute('data-length');
    if (code === 'length' && len) status.textContent = len;
    else status.innerHTML = statusHtml;
    status.hidden = false;
    if (animate) reveal(status);
  }

  // Rücksprung ohne JavaScript-Versand: kontakt.php leitet auf ?sent=1 bzw. ?error=… weiter
  try {
    // Fokus und Position erst nach dem Laden setzen (der Browser setzt sonst den Fokus des Sprungziels darüber)
    var focusLater = function (el, block) {
      el.setAttribute('tabindex', '-1');
      window.addEventListener('load', function () {
        try { el.focus({ preventScroll: true }); } catch (e) { el.focus(); }
        el.scrollIntoView({ block: block, behavior: 'instant' });
      }, { once: true });
    };
    if (/[?&]sent=1/.test(location.search)) {
      showThanks();
      history.replaceState(null, '', location.pathname + '#kontakt');
      if (thanks) focusLater(thanks, 'nearest');
    } else if (/[?&]error=/.test(location.search)) {
      showError(false, (/[?&]error=([a-z]+)/.exec(location.search) || [])[1]);
      history.replaceState(null, '', location.pathname + '#form-status');
      if (status) focusLater(status, 'center');
    }
  } catch (e) { /* ältere Browser: Seite bleibt, wie sie ist */ }

  if (form) {
    form.noValidate = true;   // mit JavaScript prüft das Script; ohne JavaScript prüft der Browser (required)
    var fields = form.querySelectorAll('input[required]:not([type=checkbox]), textarea[required]');
    var consent = form.querySelector('input[name=consent]');
    var check = function (el) {
      // Adressen ohne Endung (a@b) lässt der Browser durch, kontakt.php lehnt sie ab
      var ok = el.checkValidity() && (el.type !== 'email' || /\.[^.\s@]+$/.test(el.value.trim()));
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
    // Nachricht: Hinweis, sobald die Höchstlänge (maxlength, = Grenze in kontakt.php) erreicht ist
    var msg = form.querySelector('textarea[maxlength]');
    var msgMax = document.getElementById('f-msg-max');
    if (msg && msgMax) {
      msg.addEventListener('input', function () {
        var full = msg.value.length >= msg.maxLength;
        if (full !== !!msgMax.textContent) msgMax.textContent = full ? msgMax.getAttribute('data-text') : '';
      });
    }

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
          else { restore(); showError(true, res && res.error); }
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

  // ---- Aufklappbare Blöcke (.m-collapse): in der Mobil-Darstellung zu, sonst offen und nicht zuklappbar.
  //      data-mobile-open: auch mobil offen (z. B. die Kündigungsfrist).
  var mcs = document.querySelectorAll('details.m-collapse');
  var syncMc = function () {
    mcs.forEach(function (d) {
      var sum = d.querySelector('summary');
      if (!isSmall()) { d.open = true; sum.setAttribute('tabindex', '-1'); }
      else { d.open = d.hasAttribute('data-mobile-open'); sum.removeAttribute('tabindex'); }
    });
  };
  mcs.forEach(function (d) {
    d.querySelector('summary').addEventListener('click', function (e) { if (!isSmall()) e.preventDefault(); });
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

  // ---- Warum 925law: Überschriften je Zeile (2 Spalten) auf gleiche Höhe bringen
  var cols = window.matchMedia ? window.matchMedia('(min-width: 768px)') : null;
  var headGroups = [document.querySelectorAll('.reasons h3')];
  var equalise = function () {
    headGroups.forEach(function (heads) {
      heads.forEach(function (h) { h.style.minHeight = ''; });
      if (!(cols && cols.matches) || isSmall()) return;
      for (var i = 0; i < heads.length; i += 2) {
        var a = heads[i], b = heads[i + 1];
        if (!b) break;
        var hgt = Math.max(a.offsetHeight, b.offsetHeight);
        a.style.minHeight = hgt + 'px'; b.style.minHeight = hgt + 'px';
      }
    });
  };
  var rt;
  window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(equalise, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(equalise);

  // ---- Mobil: ruhigere Seiten durch Aufklappen, ohne Inhalt zu entfernen.
  //      Das Script setzt nur Klassen, Buttons und hidden="until-found"; versteckt wird per CSS
  //      (Mobil-Block in site.css, nur für den Bildschirm). Ohne JavaScript, am Desktop und im Druck ist alles offen.
  var EN = /^en/i.test(document.documentElement.lang || '');
  var T = EN ? { firm: 'Admission, address, reply time', glance: 'Key facts' }
             : { firm: 'Zulassung, Adresse, Antwortzeit', glance: 'Eckdaten' };
  var FIND = 'onbeforematch' in document.documentElement;   // Suche auf der Seite findet zugeklappten Text
  var uid = 0;
  var idOf = function (el) { if (!el.id) el.id = 'mf-' + (++uid); return el.id; };
  var groups = [];

  // Mobile Reihenfolge (data-m-order="#a, #b" am Elternelement): nur in der Mobil-Darstellung,
  // die Kinder werden wirklich umgehängt (Lese- und Tab-Reihenfolge = sichtbare Reihenfolge).
  var orders = [];
  document.querySelectorAll('[data-m-order]').forEach(function (box) {
    var items = box.getAttribute('data-m-order').split(',').map(function (s) {
      try { return box.querySelector(':scope > ' + s.trim()); } catch (e) { return null; }
    }).filter(Boolean);
    var orig = Array.prototype.slice.call(box.children);
    var slots = items.map(function (el) { return orig.indexOf(el); }).sort(function (a, b) { return a - b; });
    var mob = orig.slice();
    slots.forEach(function (pos, i) { mob[pos] = items[i]; });
    orders.push({ box: box, orig: orig, mob: mob, on: false });
  });
  var syncOrder = function () {
    var on = isSmall();
    orders.forEach(function (o) {
      if (o.on === on) return;
      o.on = on;
      (on ? o.mob : o.orig).forEach(function (el) { o.box.appendChild(el); });
    });
  };
  syncOrder();

  // Gruppe: root (bekommt is-folded), bodies (bekommen is-hidden), Button (aria-expanded)
  function Group(root, bodies, btn) {
    this.root = root; this.bodies = bodies; this.btn = btn; this.open = false; this.acc = false;
    root.classList.add('m-fold', 'is-folded');
    bodies.forEach(function (b) { b.classList.add('m-fold-body', 'is-hidden'); b.mfGroup = this; }, this);
    root.mfGroup = this;
    groups.push(this);
  }
  Group.prototype.set = function (open) {
    this.open = open;
    this.root.classList.toggle('is-folded', !open);
    var until = this.acc && !open && FIND && isSmall();
    this.bodies.forEach(function (b) {
      b.classList.toggle('is-hidden', !open);
      if (until) b.setAttribute('hidden', 'until-found');
      else if (b.getAttribute('hidden') === 'until-found') b.removeAttribute('hidden');
    });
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
  // Unterseiten: Angaben im Kopf aufklappbar (Beschriftung je Seite über data-m-label möglich)
  var glance = document.querySelector('.area-hero .glance');
  if (glance) fold(glance.parentNode, [glance], glance.getAttribute('data-m-label') || T.glance,
    function (b) { b.classList.add('m-more-glance'); glance.before(b); });

  // ---- Mobil: alle Abschnitte nach dem Kopfbereich als Akkordeon, immer nur einer offen.
  //      Ratgeber-Übersicht: section.sec (ohne Kontakt und ohne .m-static), Kopfzeile = Abschnittsetikett.
  //      Startseite und „Über mich“ (.m-static): kurz genug, kein Akkordeon.
  //      Unterseiten, Kosten, Artikel: .area-main > section, Kopfzeile = H2.
  //      Vorschau (zugeklappt): Text aus data-m-teaser am Abschnitt, sonst H2 bzw. Einleitung.
  var accs = [];
  function collect(node, keep, out) {
    Array.prototype.forEach.call(node.children, function (c) {
      if (keep.indexOf(c) >= 0) return;
      if (keep.some(function (k) { return c.contains(k); })) collect(c, keep, out);
      else out.push(c);
    });
  }
  function teaserFor(sec, after) {
    var t = sec.getAttribute('data-m-teaser');
    if (!t || !after) return null;
    var p = document.createElement('p');
    p.className = 'm-teaser-x';
    p.setAttribute('aria-hidden', 'true');   // Screenreader hören die Vorschau über aria-describedby am Button
    p.textContent = t;
    after.after(p);
    return p;
  }
  function addAcc(sec, head, teaser) {
    if (!head) return;
    var keep = [head]; if (teaser) keep.push(teaser);
    var bodies = []; collect(sec, keep, bodies);
    if (!bodies.length) return;
    var g = new Group(sec, bodies, null);
    g.acc = true;
    g.head = head; g.teaser = teaser;
    sec.classList.add('m-acc');
    head.classList.add('m-acc-head');
    if (teaser) teaser.classList.add('m-teaser');
    accs.push(g);
  }
  document.querySelectorAll('main section.sec:not(.contact):not(.m-static)').forEach(function (sec) {
    var label = sec.querySelector('.sec-label');
    var h2 = sec.querySelector('h2');
    if (label && label !== h2) addAcc(sec, label, teaserFor(sec, label) || h2);
    else addAcc(sec, h2, teaserFor(sec, h2) || sec.querySelector('.lead'));
  });
  document.querySelectorAll('.area-main > section').forEach(function (sec) {
    var h2 = sec.querySelector(':scope > h2');
    addAcc(sec, h2, teaserFor(sec, h2));
  });
  groups.forEach(function (g) { g.set(false); });
  if (accs.length) document.documentElement.classList.add('m-acc-on');

  // Öffnen schließt die anderen. Die angetippte Zeile bleibt zuerst unter dem Finger stehen
  // (kein Sprung, wenn darüber eine lange Zeile zuklappt), dann kurzer Weg unter die Kopfleiste.
  // Lag der Fokus in einer Zeile, die dabei zuklappt, geht er auf den Button der neuen Zeile.
  var openAcc = function (g, scroll) {
    var a = document.activeElement, lost = false;
    var before = g.head.getBoundingClientRect().top;
    accs.forEach(function (o) {
      if (o !== g && o.open) {
        if (a && o.bodies.some(function (b) { return b.contains(a); })) lost = true;
        o.set(false);
      }
    });
    g.set(true);
    if (isSmall()) g.bodies.forEach(reveal);
    if (lost && g.btn) { try { g.btn.focus({ preventScroll: true }); } catch (e) { g.btn.focus(); } }
    if (scroll && isSmall()) {
      var shift = g.head.getBoundingClientRect().top - before;
      if (Math.abs(shift) > 1) window.scrollBy({ top: shift, behavior: 'instant' });
      g.head.scrollIntoView({ block: 'start', behavior: calm() ? 'instant' : 'smooth' });
    }
  };
  // Kopfzeile nur mobil in einen Button verpacken (Desktop: normale Überschrift bzw. Etikett)
  var syncAcc = function () {
    var on = isSmall();
    accs.forEach(function (g) {
      var btn = g.head.querySelector(':scope > .m-acc-btn');
      if (on && !btn) {
        btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'm-acc-btn';
        var txt = document.createElement('span'); txt.className = 'm-acc-txt';
        while (g.head.firstChild) txt.appendChild(g.head.firstChild);
        btn.appendChild(txt);
        g.head.appendChild(btn);
        btn.setAttribute('aria-controls', g.bodies.map(idOf).join(' '));
        if (g.teaser) btn.setAttribute('aria-describedby', idOf(g.teaser));
        btn.addEventListener('click', function () { if (g.open) g.set(false); else openAcc(g, true); });
        g.btn = btn;
        btn.setAttribute('aria-expanded', String(g.open));
      } else if (!on && btn) {
        var t = btn.querySelector('.m-acc-txt') || btn;
        while (t.firstChild) g.head.insertBefore(t.firstChild, btn);
        btn.remove();
        g.btn = null;
      }
    });
  };
  syncAcc();
  syncMc();
  equalise();
  onSmall(function () {
    syncOrder(); syncAcc(); syncMc(); equalise();
    groups.forEach(function (g) { g.set(g.open); });   // hidden="until-found" nur in der Mobil-Darstellung
  });
  // Vorschau (zugeklappt) ist ebenfalls antippbar; für Tastatur und Screenreader genügt der Button
  accs.forEach(function (g) {
    if (g.teaser) g.teaser.addEventListener('click', function () {
      if (!g.open && isSmall()) openAcc(g, true);
    });
  });

  // Sprungziele (Menü, #kontakt, #faustregeln, Adresse mit #…, Suche auf der Seite): Bereich öffnen, andere schließen
  var openFor = function (el) {
    var changed = false;
    for (var n = el; n && n !== document.body; n = n.parentElement) {
      if (n.mfGroup && !n.mfGroup.open) {
        if (accs.indexOf(n.mfGroup) >= 0) openAcc(n.mfGroup, false);
        else if (n.classList.contains('m-fold-body')) n.mfGroup.set(true);
        changed = true;
      }
    }
    return changed;
  };
  var hashTarget = function () {
    var id = '';
    try { id = decodeURIComponent((location.hash || '').slice(1)); } catch (e) { return null; }
    return id ? document.getElementById(id) : null;
  };
  // Ohne Verhalten 'instant' scrollt der Browser wegen scroll-behavior: smooth weich und
  // konkurriert mit seinem eigenen Sprung zum Anker (Zurück/Vor, Laden mit #…).
  var openHash = function (jump) {
    var el = hashTarget();
    if (!el) return;
    var changed = openFor(el);
    if ((jump || changed) && isSmall()) el.scrollIntoView({ block: 'start', behavior: 'instant' });
  };
  openHash(true);
  // Der Browser springt beim Laden ggf. später selbst zum Anker (vor dem Zuklappen berechnet): einmal nachziehen
  window.addEventListener('load', function () {
    var el = hashTarget();
    if (!el || !isSmall() || el === document.activeElement) return;
    var pad = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
    if (Math.abs(el.getBoundingClientRect().top - pad) > 24) openHash(true);
  }, { once: true });
  window.addEventListener('hashchange', function () { openHash(false); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || a.pathname !== location.pathname) return;
    var el = null;
    try { el = document.getElementById(decodeURIComponent(a.hash.slice(1))); } catch (err) { el = null; }
    if (el) openFor(el);
  });
  // Suche auf der Seite (Strg+F) hat Text in einer zugeklappten Zeile gefunden: Zeile öffnen
  document.addEventListener('beforematch', function (e) { openFor(e.target); });

  // ---- Drucken: alles aufklappen, danach den vorherigen Zustand wiederherstellen
  var printOpened = [];
  window.addEventListener('beforeprint', function () {
    document.querySelectorAll('details:not([open]):not(.menu)').forEach(function (d) { d.open = true; printOpened.push(d); });
    document.querySelectorAll('[hidden="until-found"]').forEach(function (b) { b.removeAttribute('hidden'); });
  });
  window.addEventListener('afterprint', function () {
    printOpened.forEach(function (d) { d.open = false; });
    printOpened = [];
    groups.forEach(function (g) { g.set(g.open); });
  });
})();
