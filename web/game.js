import { renderer } from './gl.js';

const root = document.querySelector('#game');
let canvas = document.querySelector('canvas');
const status = document.querySelector('#status');
const actions = document.querySelector('#actions');
const state = document.querySelector('#state');
const art = ['ui.png', 'ignis.jpg', 'nord.jpg', 'titan.jpg', 'volt.jpg', 'sky.jpg'];
const soundNames = ['click', 'select', 'launch', 'transform', 'smash', 'burst', 'block', 'win', 'lose'];
const phases = [
  'Выбор бойца',
  'Выбери карту и брось шар',
  'Бросок',
  'Превращение',
  'Выбери приём',
  'Столкновение',
  'Возврат',
  'Конец боя'
];

async function read(path, binary = false) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: ${response.status}`);
  return binary ? response.arrayBuffer() : response.text();
}
async function loadImage(file) {
  const img = new Image();
  img.src = 'art/' + file;
  await img.decode();
  return img;
}

function soundBoard() {
  let ctx;
  const buffers = [];
  const samples = soundNames.map((s) => read(`sfx/${s}.wav`, true).catch(() => null));
  return {
    unlock() {
      if (!window.AudioContext) return;
      if (!ctx) {
        ctx = new AudioContext();
        samples.forEach(async (sample, i) => {
          const data = await sample;
          if (data) buffers[i] = await ctx.decodeAudioData(data);
        });
      }
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
    },
    play(mask) {
      if (!mask || !ctx) return;
      buffers.forEach((buf, i) => {
        if (!(mask & (1 << i))) return;
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.connect(ctx.destination);
        src.start();
      });
    }
  };
}

function bindInput(game, sounds) {
  function syncWindow() {
    game.window_state(+!!document.fullscreenEnabled, +!!document.fullscreenElement);
  }
  function host(command) {
    if (command === 1) {
      const op = document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen();
      op.catch(syncWindow);
    }
  }
  syncWindow();
  document.addEventListener('fullscreenchange', syncWindow);
  let pointerId = null;
  function pointer(event, type) {
    if (pointerId !== null && pointerId !== event.pointerId) return;
    const b = canvas.getBoundingClientRect();
    host(game.pointer(type, (event.clientX - b.x) / b.width, (event.clientY - b.y) / b.height));
  }
  root.addEventListener('pointerdown', (event) => {
    if (event.button !== 0 || pointerId !== null) return;
    sounds.unlock();
    pointerId = event.pointerId;
    root.setPointerCapture(pointerId);
    pointer(event, 1);
  });
  root.addEventListener('pointermove', (e) => pointer(e, 0));
  for (const type of ['pointerup', 'pointercancel']) {
    root.addEventListener(type, (event) => {
      if (event.pointerId !== pointerId) return;
      pointer(event, type === 'pointerup' ? 2 : 3);
      pointerId = null;
      if (event.pointerType !== 'mouse') game.pointer(0, -1, -1);
      if (document.activeElement instanceof HTMLButtonElement) document.activeElement.blur();
    });
  }
  root.addEventListener('pointerleave', () => {
    if (pointerId === null) game.pointer(0, -1, -1);
  });
  root.addEventListener('contextmenu', (e) => e.preventDefault());
  // Space/Enter on a tab-focused control must activate *that* control.
  actions.addEventListener('click', (event) => {
    if (event.detail !== 0 || event.target.tagName !== 'BUTTON') return;
    sounds.unlock();
    const { x, y, width, height } = event.target.getBoundingClientRect();
    const a = (x + width / 2) / canvas.clientWidth,
      b = (y + height / 2) / canvas.clientHeight;
    game.pointer(1, a, b);
    host(game.pointer(2, a, b));
    game.pointer(0, -1, -1);
  });
  const codes = {
    Space: 32,
    Enter: 13,
    Escape: 27,
    ArrowLeft: 37,
    ArrowRight: 39,
    KeyA: 65,
    KeyD: 68,
    KeyF: 70,
    KeyH: 72,
    KeyM: 77,
    KeyP: 80,
    Digit1: 49,
    Digit2: 50,
    Digit3: 51,
    Digit4: 52
  };
  window.addEventListener('keydown', (event) => {
    const code = codes[event.code];
    if (!code || event.altKey || event.ctrlKey || event.metaKey) return;
    if ((code === 13 || code === 32) && event.target.tagName === 'BUTTON') return;
    event.preventDefault();
    if (event.repeat) return;
    sounds.unlock();
    host(game.key(code));
  });
  const blur = () => {
    pointerId = null;
    game.key(0);
  };
  window.addEventListener('blur', blur);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) blur();
  });
}

// Mirror the immediate-mode control rectangles without rebuilding the DOM every frame.
function accessibility(game) {
  const bytes = new Uint8Array(game.memory.buffer);
  const decoder = new TextDecoder();
  let last = '';
  return (count, phase, round) => {
    const address = game.controls();
    const controls = new Int32Array(bytes.buffer, address, count * 6);
    const rects = new Float32Array(bytes.buffer, address, count * 6);
    const key = controls.join(',') + ':' + phase + ':' + round;
    if (key === last) return;
    last = key;
    const focused = document.activeElement?.dataset.control;
    actions.replaceChildren();
    for (let i = 0; i < count * 6; i += 6) {
      const button = document.createElement('button');
      const name = controls[i + 5];
      button.setAttribute('aria-label', decoder.decode(bytes.subarray(name, bytes.indexOf(0, name))));
      button.dataset.control = controls[i];
      const [x, y, w, h] = rects.subarray(i + 1, i + 5);
      Object.assign(button.style, {
        left: `${x * 100}%`,
        top: `${y * 100}%`,
        width: `${w * 100}%`,
        height: `${h * 100}%`
      });
      actions.append(button);
      if (focused === button.dataset.control) button.focus({ preventScroll: true });
    }
    state.textContent = (phase ? `Раунд ${round}. ` : '') + phases[phase];
  };
}

async function start() {
  const [wasm, vert, frag, images] = await Promise.all([
    read('beastcore.wasm', true),
    read('shaders/game.vert'),
    read('shaders/game.frag'),
    Promise.all(art.map(loadImage))
  ]);
  const { instance } = await WebAssembly.instantiate(wasm, {
    wasi_snapshot_preview1: {
      random_get(ptr, len) {
        crypto.getRandomValues(new Uint8Array(instance.exports.memory.buffer, ptr, len));
        return 0;
      }
    }
  });
  const game = instance.exports;
  game._initialize();
  const storageKey = 'beastcore:v1';
  let prefs = 4,
    wins = 0;
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey));
    if (saved) {
      prefs = saved.prefs | 0;
      wins = saved.wins | 0;
    }
  } catch {
    /* Storage can be disabled in embedded views. */
  }
  game.game_init(crypto.getRandomValues(new Uint32Array(1))[0], prefs, wins);
  const preferred = new URLSearchParams(location.search).get('renderer');
  let gl =
    preferred === 'cpu'
      ? null
      : canvas.getContext('webgl2', {
          alpha: false,
          antialias: true,
          depth: true,
          failIfMajorPerformanceCaveat: preferred !== 'webgl'
        });
  // Translating GLSL through a software driver is considerably slower than
  // rasterising our small meshes directly, especially for the timing meter.
  if (gl && preferred !== 'webgl') {
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    if (info && /swiftshader|llvmpipe|softpipe/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL))) {
      const replacement = canvas.cloneNode();
      canvas.replaceWith(replacement);
      canvas = replacement;
      gl = null;
    }
  }
  const render = gl
    ? renderer(gl, vert, frag, images)
    : (await import('./software.js')).software(canvas, images, game);
  if (gl) {
    canvas.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      game.key(0);
    });
    canvas.addEventListener('webglcontextrestored', () => location.reload());
  }
  const updateControls = accessibility(game);
  const sounds = soundBoard();
  bindInput(game, sounds);
  const memory = game.memory.buffer;
  const vertices = game.vertices(),
    batches = game.batches();
  const camera = new Float32Array(memory, game.view(), 19);
  let last = performance.now();
  function draw(now) {
    const dt = Math.max(0, (now - last) / 1000);
    last = now;
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    if (!w || !h || gl?.isContextLost()) {
      requestAnimationFrame(draw);
      return;
    }
    const pixelRatio = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(3200000 / (w * h)));
    const width = Math.round(w * pixelRatio),
      height = Math.round(h * pixelRatio);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    const info = new Int32Array(memory, game.frame(dt, width, height), 9);
    const [nv, nb, nc, sfx, options, score, phase, round, cursor] = info;
    if (nb < 0) throw new Error('Frame buffer overflow');
    render(new Uint8Array(memory, vertices, nv * 28), new Int32Array(memory, batches, nb * 3), camera);
    updateControls(nc, phase, round);
    const css = ['default', 'pointer', 'grab', 'grabbing'][cursor];
    if (root.style.cursor !== css) root.style.cursor = css;
    sounds.play(sfx);
    if (prefs !== options || wins !== score) {
      prefs = options;
      wins = score;
      try {
        localStorage.setItem(storageKey, JSON.stringify({ prefs, wins }));
      } catch {
        /* optional */
      }
    }
    requestAnimationFrame(draw);
  }
  draw(last);
  status.hidden = true;
}
start().catch((error) => {
  console.error(error);
  status.querySelector('span').textContent = 'Не удалось запустить игру. ' + error.message;
});
