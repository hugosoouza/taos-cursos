/* Capa animada (teste): escala o palco para cobrir a área e anima as camadas com GSAP */
(function () {
  var capa = document.querySelector('.capa-arte');
  if (!capa) return;
  var stage = capa.querySelector('.ca-stage');
  var celular = window.matchMedia('(max-width: 760px)');
  // as camadas animadas só são baixadas no computador; o celular usa a imagem pronta
  function carrega() {
    if (celular.matches) return;
    capa.querySelectorAll('.ca-stage img[data-src]').forEach(function (i) { i.src = i.getAttribute('data-src'); i.removeAttribute('data-src'); });
  }
  carrega();
  celular.addEventListener && celular.addEventListener('change', carrega);

  function encaixa() {
    if (celular.matches) { capa.style.height = ''; capa.style.paddingTop = ''; return; } // no celular é só a imagem
    var w = stage.offsetWidth, h = stage.offsetHeight, cw = capa.clientWidth;
    // a arte ocupa a largura toda; a altura acompanha a proporção (com um mínimo no computador)
    var s = celular.matches ? cw / w : Math.max(cw / w, 520 / h);
    var ch = celular.matches ? h * s : Math.min(h * s, Math.max(520, cw / w * h));
    // no celular a arte fica em cima e os botões descem logo abaixo dela
    capa.style.height = celular.matches ? '' : ch + 'px';
    capa.style.paddingTop = celular.matches ? ch + 'px' : '';
    stage.style.top = (ch / 2) + 'px';
    stage.style.transform = 'translate(-50%, -50%) scale(' + s + ')';
  }
  encaixa();
  // no celular a barra do navegador some e aparece ao rolar e dispara "resize"; só refaz se a largura mudar
  var larg = window.innerWidth;
  window.addEventListener('resize', function () { if (window.innerWidth !== larg) { larg = window.innerWidth; encaixa(); } });
  celular.addEventListener && celular.addEventListener('change', encaixa);

  // no celular não roda nenhuma animação em JavaScript: só uma entrada simples em CSS
  if (celular.matches) { capa.classList.add('ca-in'); return; }
  if (!window.gsap || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var g = window.gsap, q = function (s) { return capa.querySelector(s); };
  var leve = celular.matches; // no celular: sem desfoque animado e com menos movimento contínuo
  var borra = function (px) { return leve ? 'blur(0px)' : 'blur(' + px + 'px)'; };

  var tl = g.timeline({ defaults: { ease: 'expo.out' } });
  tl.fromTo('#ca-bg', { scale: 1.16, y: 30 }, { scale: 1.03, y: 0, duration: 1.4 }, 0)
    .fromTo('#ca-people', { scale: 1.1, y: 70, opacity: 0, transformOrigin: '50% 100%' }, { scale: 1, y: 0, opacity: 1, duration: 1.3 }, 0)
    .fromTo('#ca-gblur', { scale: .5, rotation: -30, opacity: 0 }, { scale: 1, rotation: 0, opacity: 1, duration: 1.1 }, .05)
    .fromTo('#ca-yellow', { scale: .4, rotation: 40, opacity: 0 }, { scale: 1, rotation: 0, opacity: 1, duration: 1.1 }, .15)
    .fromTo('#ca-blue', { scale: .4, rotation: -40, opacity: 0 }, { scale: 1, rotation: 0, opacity: 1, duration: 1.1 }, .4);
  ['#ca-w1', '#ca-w2', '#ca-w3', '#ca-w4'].forEach(function (id, i) {
    tl.fromTo(id, { opacity: 0, filter: borra(10), y: 14 }, { opacity: 1, filter: 'blur(0px)', y: 0, duration: .35, ease: 'power4.out', clearProps: 'filter,transform,opacity' }, .25 + i * .09);
  });
  tl.fromTo('#ca-w5', { opacity: 0, scale: 1.6, filter: borra(14), transformOrigin: '50% 55%' }, { opacity: 1, scale: 1, filter: 'blur(0px)', duration: .5, clearProps: 'filter,transform,opacity' }, .7)
    .fromTo('#ca-bg', { scale: 1.03 }, { scale: 1.06, duration: .08, ease: 'power2.out', yoyo: true, repeat: 1 }, .72)
    .fromTo('#ca-green', { scale: 0, rotation: -120 }, { scale: 1, rotation: 0, duration: .8, ease: 'back.out(1.8)' }, .95);
  [['#ca-logo', -7, 1.1], ['#ca-sym', 9, 1.22], ['#ca-umdia', -6, 1.34], ['#ca-aprov', -6, 1.46], ['#ca-modo', -7, 1.6], ['#ca-cafe', 8, 1.72]].forEach(function (p) {
    tl.fromTo(p[0], { scale: .15, rotation: p[1] - 28, opacity: 0 }, { scale: 1, rotation: p[1], opacity: 1, duration: .6, ease: 'back.out(1.7)' }, p[2]);
  });
  tl.fromTo('.ca-cta > *', { opacity: 0, y: 18 }, { opacity: 1, y: 0, duration: .7, stagger: .12, ease: 'power3.out' }, 1.6);

  // depois da entrada: movimento lento contínuo, pausado quando a capa sai da tela
  var idle = g.timeline({ paused: true });
  tl.add(function () {
    idle.to('#ca-green', { rotation: '+=360', duration: 24, ease: 'none', repeat: -1 }, 0);
    ['#ca-sym', '#ca-modo'].concat(leve ? [] : ['#ca-logo', '#ca-umdia', '#ca-aprov', '#ca-cafe']).forEach(function (id, i) {
      idle.to(id, { y: i % 2 ? -14 : 12, rotation: '+=' + (i % 2 ? 2 : -2), duration: 2.6 + i * .35, ease: 'sine.inOut', yoyo: true, repeat: -1 }, 0);
    });
    if (!leve) {
      idle.to('#ca-gblur', { rotation: '+=360', duration: 60, ease: 'none', repeat: -1 }, 0);
      idle.to('#ca-yellow', { rotation: '-=360', duration: 50, ease: 'none', repeat: -1 }, 0);
      idle.to('#ca-blue', { rotation: '+=360', duration: 45, ease: 'none', repeat: -1 }, 0);
      idle.to('#ca-people', { y: -10, duration: 4, ease: 'sine.inOut', yoyo: true, repeat: -1 }, 0);
    }
    if (visivel) idle.play();
  }, 2.4);
  var visivel = true;
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (e) {
      visivel = e[0].isIntersecting;
      if (tl.progress() === 1) visivel ? idle.play() : idle.pause();
    }).observe(capa);
  }

  // movimento do mouse dá profundidade (só no computador)
  if (!celular.matches && window.matchMedia('(hover: hover)').matches) {
    var camadas = [['#ca-bg', 10], ['#ca-gblur', 18], ['#ca-yellow', 22], ['#ca-aprov', 26], ['#ca-people', 16], ['#ca-headwrap', 30], ['#ca-logo', 36], ['#ca-sym', 40], ['#ca-modo', 34], ['#ca-cafe', 38], ['#ca-umdia', 30], ['#ca-blue', 24]];
    var setters = camadas.map(function (c) { return [g.quickTo(q(c[0]), 'x', { duration: .9, ease: 'power3' }), g.quickTo(q(c[0]), 'yPercent', { duration: .9, ease: 'power3' }), c[1]]; });
    capa.addEventListener('mousemove', function (e) {
      var r = capa.getBoundingClientRect(), dx = (e.clientX - r.left) / r.width - .5, dy = (e.clientY - r.top) / r.height - .5;
      setters.forEach(function (s) { s[0](-dx * s[2]); s[1](-dy * s[2] / 20); });
    });
  }
})();
