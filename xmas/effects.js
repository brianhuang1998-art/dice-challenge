// Christmas theme, step 2: builds the string lights and the falling snow (styled in theme.css).
(() => {
  const el = (tag, cls) => Object.assign(document.createElement(tag), { className: cls || '' });
  const rand = (min, max) => min + Math.random() * (max - min);

  function snow(flakes, height) {
    const box = el('div', 'xmas-snow');
    box.setAttribute('aria-hidden', 'true');
    box.style.setProperty('--h', `${height}px`);
    for (let sheet = 0; sheet < 2; sheet++) {
      const layer = el('b');
      for (let n = 0; n < flakes / 2; n++) {
        const size = rand(3, 8);
        const left = rand(0, 100);
        const top = rand(0, height);
        const opacity = rand(0.35, 0.85);
        for (const copy of [0, 1]) {
          const f = el('i');
          Object.assign(f.style, {
            left: `${left}%`, top: `${top + copy * height}px`,
            width: `${size}px`, height: `${size}px`, opacity,
          });
          layer.append(f);
        }
      }
      box.append(layer);
    }
    return box;
  }

  function lights(swags, perSwag) {
    const box = el('div', 'xmas-lights');
    box.setAttribute('aria-hidden', 'true');
    // the wire sags from 4px down to 20px in each swag (40px tall box)
    let d = 'M0 4';
    for (let s = 0; s < swags; s++) d += ` Q${s + 0.5} 36 ${s + 1} 4`;
    box.innerHTML = `<svg viewBox="0 0 ${swags} 40" preserveAspectRatio="none">
      <path d="${d}" fill="none" stroke="#d9ae66" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
    const colors = ['#ffd873', '#ff4d67', '#fff6e8', '#5fd39a'];
    const groups = [el('b'), el('b')];  // neighbouring bulbs twinkle in turn
    for (let n = 0; n < swags * perSwag; n++) {
      const t = (n % perSwag + 0.5) / perSwag;
      const b = el('i');
      b.style.left = `${(Math.floor(n / perSwag) + t) / swags * 100}%`;
      b.style.top = `${4 + 64 * t * (1 - t) + 2}px`;  // on the curve, hanging just below it
      b.style.setProperty('--b', colors[n % colors.length]);
      groups[n % 2].append(b);
    }
    box.append(...groups);
    return box;
  }

  const card = document.getElementById('card');
  card.prepend(snow(34, 1240));  // first child: the characters stand in front of the flakes
  card.append(lights(5, 4));
  document.getElementById('overArea').prepend(snow(40, Math.max(innerHeight, 1400)));

  // hold the decorations still while a die is dragged
  for (const die of document.querySelectorAll('.dice-pedestal')) {
    die.addEventListener('pointerdown', () => card.classList.add('xmas-busy'));
  }
  for (const type of ['pointerup', 'pointercancel']) {
    window.addEventListener(type, () => card.classList.remove('xmas-busy'), true);
  }
})();
