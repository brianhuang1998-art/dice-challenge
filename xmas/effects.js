// Christmas theme, step 2: builds the string lights and the falling snow (styled in theme.css).
(() => {
  const el = (tag, cls) => Object.assign(document.createElement(tag), { className: cls || '' });
  const rand = (min, max) => min + Math.random() * (max - min);

  function snow(flakes, height) {
    const box = el('div', 'xmas-snow');
    box.setAttribute('aria-hidden', 'true');
    box.style.setProperty('--h', `${height}px`);
    // one sheet: every moving layer costs the graphics card a full-size picture each frame
    const layer = el('b');
    for (let n = 0; n < flakes; n++) {
      const size = rand(3, 8);
      const left = rand(0, 100);
      const top = rand(0, height);
      const opacity = rand(0.3, 0.85);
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

  // The left girl's picture is 340px taller than the original (room for the upright hat), so the die in
  // her hand sits lower in the picture, as a fraction of its height. Keep in step with make_hats.py.
  const HAT_PAD = 340, ORIGINAL_HEIGHT = 872;
  HAND_DIE.y = (HAND_DIE.y * ORIGINAL_HEIGHT + HAT_PAD) / (ORIGINAL_HEIGHT + HAT_PAD);
  placeHandDie();

  // The girl's picture has the original pink die painted in her hand, and the die on top of it flies off on every
  // roll. A second Christmas die stays in her hand underneath, so the pink one never shows.
  const restDie = handDie.cloneNode(true);
  restDie.removeAttribute('id');
  handDie.before(restDie);
  const basePlaceHandDie = placeHandDie;
  placeHandDie = function () {
    basePlaceHandDie();
    const { x, y, k } = handSpot();  // also while the other die is flying
    restDie.style.transform = `translate(${x}px, ${y}px) scale(${k})`;
  };
  placeHandDie();

  // Final screen, portrait: the win pictures form a rectangular frame around the card, as many columns
  // and rows as fit. The ring layout of the base page tops out near 54px for 30 pictures; the frame holds 90px
  // ones (needs the taller stage set in theme.css). Landscape keeps the ring.
  const ringLayout = placeAroundCard;
  placeAroundCard = function (imgs, w, h, cardW, cardH) {
    if (!matchMedia('(max-aspect-ratio: 1/1)').matches) return ringLayout(imgs, w, h, cardW, cardH);
    const FRAME_PICTURE = 90;  // the size asked for; a bigger frame would only add space between pictures
    const n = imgs.length, gap = 8, room = 14;  // least gap between pictures / between the card and the frame
    let best = null;
    for (let nx = 2; nx <= 14; nx++) {
      for (let ny = 2; ny <= 14; ny++) {
        const slots = 2 * nx + 2 * ny - 4;
        if (slots < n) continue;
        const size = Math.floor(Math.min((w - (nx - 1) * gap) / nx, (h - (ny - 1) * gap) / ny, FRAME_PICTURE));
        if (size < 40) continue;
        if (w - 2 * (size + gap) < cardW + 2 * room || h - 2 * (size + gap) < cardH + 2 * room) continue;  // the card must fit inside
        if (!best || size > best.size || (size === best.size && slots < best.slots)) best = { nx, ny, size, slots };
      }
    }
    if (!best) return ringLayout(imgs, w, h, cardW, cardH);
    const { nx, ny, size, slots } = best;
    const stepX = (w - size) / (nx - 1), stepY = (h - size) / (ny - 1);  // spread to the box edges
    const at = (c, r) => [(c - (nx - 1) / 2) * stepX, (r - (ny - 1) / 2) * stepY];
    const ring = [];  // clockwise from the top-left corner
    for (let c = 0; c < nx; c++) ring.push(at(c, 0));
    for (let r = 1; r < ny; r++) ring.push(at(nx - 1, r));
    for (let c = nx - 2; c >= 0; c--) ring.push(at(c, ny - 1));
    for (let r = ny - 2; r >= 1; r--) ring.push(at(0, r));
    const start = Math.floor(nx / 2);  // the pop-in begins at the top centre
    const centres = Array.from({ length: n }, (_, i) => ring[(start + Math.floor(i * slots / n)) % slots]);
    putOnRing(imgs, centres, size, w, h);
  };

  // The prize rain (cash out and clearing every stage) falls as Christmas things instead of hearts and crowns.
  // The base page builds the rain; this only swaps the symbols on the pieces it just made.
  const XMAS_RAIN = ['🎁', '❄️', '🎄', '⭐', '🔔', '🎅', '🦌', '⛄', '🧦', '🍬'];
  const baseRain = heartRain;
  heartRain = function () {
    baseRain();
    const pieces = [...document.querySelectorAll('.heart-rain:last-of-type span')];
    const kept = pieces.filter((piece, i) => {
      const keep = !lighterRain || i % 5 < 3;  // lighter rain: 24 of the 40 pieces
      if (!keep) piece.remove();
      return keep;
    });
    kept.forEach((piece, i) => { piece.textContent = XMAS_RAIN[i % XMAS_RAIN.length]; });
  };

  // Stopping partway (cash out) gets a lighter rain than clearing every stage.
  let lighterRain = false;
  const baseCashOut = cashOut;
  cashOut = function () {
    lighterRain = true;
    try { baseCashOut(); } finally { lighterRain = false; }
  };

  // The current stage's win chance, shown at the end of the stage line. It can be turned off in the editor;
  // the choice has its own storage key, because the base page shares this origin and its settings.
  const RATE_KEY = 'diceGameXmasShowRate.v1';
  let showRate = true;
  try { showRate = localStorage.getItem(RATE_KEY) !== '0'; } catch (e) {}
  const baseStageLabel = updateStageLabel;
  updateStageLabel = function () {
    baseStageLabel();
    if (!showRate) return;
    const pill = el('span', 'win-rate');
    pill.textContent = `🎯 ${ladder[stage - 1].rate}%`;
    stageLabel.append(pill);
  };
  updateStageLabel();

  const rateLabel = el('label');
  rateLabel.innerHTML = `📊 확률 표시 <span class="en">Win %</span>
    <select><option value="1">켜기 · On</option><option value="0">끄기 · Off</option></select>`;
  const rateSelect = rateLabel.querySelector('select');
  setOdds.before(el('i', 'set-break'));  // the odds and this switch share a line of their own
  setOdds.before(rateLabel);
  editBtn.addEventListener('click', () => { rateSelect.value = showRate ? '1' : '0'; });
  document.getElementById('resetPrizes').addEventListener('click', () => { rateSelect.value = '1'; });
  editorForm.addEventListener('submit', (e) => {  // runs after the base handler, which blocks an invalid save
    if (e.defaultPrevented) return;
    showRate = rateSelect.value === '1';
    try { localStorage.setItem(RATE_KEY, rateSelect.value); } catch (err) {}
    updateStageLabel();
  });

  const card = document.getElementById('card');
  card.prepend(snow(34, 1240));  // first child: the characters stand in front of the flakes
  card.append(lights(5, 4));
  document.getElementById('overArea').prepend(snow(40, Math.max(innerHeight, 1400)));

  // While a die is dragged, and while it keeps spinning after release, the snow fades out and the lights
  // hold still, so the graphics card only has the dice to redraw (theme.css).
  const SPIN_AFTER_RELEASE_MS = 1500;
  let busyTimer = null;
  for (const die of document.querySelectorAll('.dice-pedestal')) {
    die.addEventListener('pointerdown', () => {
      clearTimeout(busyTimer);
      card.classList.add('xmas-busy');
    });
  }
  for (const type of ['pointerup', 'pointercancel']) {
    window.addEventListener(type, () => {
      if (!card.classList.contains('xmas-busy')) return;
      clearTimeout(busyTimer);
      busyTimer = setTimeout(() => card.classList.remove('xmas-busy'), SPIN_AFTER_RELEASE_MS);
    }, true);
  }
})();
