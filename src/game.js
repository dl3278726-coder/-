import { createRenderer, drawScene } from "./renderer.js";

const WIDTH = 960;
const HEIGHT = 540;
const ARENA = { left: 280, right: 680, top: 191, bottom: 467 };
const MAX_HP = 24;
const MAX_ENEMY_HP = 36;
const COMMANDS = ["fight", "act", "item", "mercy"];

const canvas = document.querySelector("#gameCanvas");
const renderer = createRenderer(canvas);
const phaseBadge = document.querySelector("#phaseBadge");
const messageText = document.querySelector("#messageText");
const dialogueLabel = document.querySelector("#dialogueLabel");
const commandMenu = document.querySelector("#commandMenu");
const choiceMenu = document.querySelector("#choiceMenu");
const timingPanel = document.querySelector("#timingPanel");
const dodgePanel = document.querySelector("#dodgePanel");
const resultPanel = document.querySelector("#resultPanel");
const playerMeter = document.querySelector("#playerMeter");
const playerHpText = document.querySelector("#playerHpText");
const enemyMeter = document.querySelector("#enemyMeter");
const enemyHpText = document.querySelector("#enemyHpText");
const resolveText = document.querySelector("#resolveText");
const resolvePips = [...document.querySelectorAll("#resolvePips i")];
const commandOverline = document.querySelector("#commandOverline");
const commandTitle = document.querySelector("#commandTitle");
const commandHint = document.querySelector("#commandHint");
const mercySub = document.querySelector("#mercySub");
const roundText = document.querySelector("#roundText");
const sceneResult = document.querySelector("#sceneResult");
const sceneResultEyebrow = document.querySelector("#sceneResultEyebrow");
const sceneResultTitle = document.querySelector("#sceneResultTitle");
const sceneResultSub = document.querySelector("#sceneResultSub");
const resultTitle = document.querySelector("#resultTitle");
const resultCopy = document.querySelector("#resultCopy");
const soundToggle = document.querySelector("#soundToggle");

const state = {
  phase: "command",
  message: "Пыль оседает на камнях. Дио преграждает путь — за твоей спиной друзья. Что будешь делать?",
  hp: MAX_HP,
  enemyHp: MAX_ENEMY_HP,
  resolve: 0,
  turn: 1,
  round: 0,
  selectedAction: 0,
  selectedChoice: 0,
  choices: [],
  items: { coffee: 1, candy: 2 },
  bullets: [],
  player: { x: 480, y: 415, invulnerability: 0 },
  timingClock: 0,
  timingPosition: 1,
  attack: null,
  guardNext: false,
  guardActive: false,
  slowNext: false,
  result: "",
  worldTime: 0,
};

const heldKeys = new Set();
let randomSeed = 19881203;
let lastFrame = performance.now();
let pointerHeld = false;
let soundEnabled = false;
let audioContext = null;
let animationFrame = 0;

const actChoices = [
  { id: "observe", glyph: "◉", title: "ПРОСЛЕДИТЬ РИТМ", detail: "Решимость +1 · замедлить волну" },
  { id: "taunt", glyph: "↗", title: "БРОСИТЬ ВЫЗОВ", detail: "Задеть гордость Дио · +1" },
  { id: "guard", glyph: "✦", title: "ПРИЗВАТЬ СТАР ПЛАТИНУМ", detail: "Снизить урон в следующем раунде" },
  { id: "back", glyph: "←", title: "ВЕРНУТЬСЯ", detail: "" },
];

function random() {
  randomSeed = (Math.imul(randomSeed, 1664525) + 1013904223) >>> 0;
  return randomSeed / 4294967296;
}

function setMessage(message) {
  state.message = message;
  messageText.textContent = message;
}

function setPhase(phase) {
  state.phase = phase;
  updateUI();
}

function updateStatus() {
  playerMeter.style.width = `${Math.max(0, (state.hp / MAX_HP) * 100)}%`;
  playerHpText.textContent = `${state.hp} / ${MAX_HP}`;
  enemyMeter.style.width = `${Math.max(0, (state.enemyHp / MAX_ENEMY_HP) * 100)}%`;
  enemyHpText.textContent = `${state.enemyHp} / ${MAX_ENEMY_HP}`;
  resolveText.textContent = `${state.resolve} / 3`;
  document.querySelector("#resolvePips").setAttribute("aria-label", `Решимость: ${state.resolve} из 3`);
  resolvePips.forEach((pip, index) => pip.classList.toggle("is-filled", index < state.resolve));
  mercySub.textContent = state.resolve >= 3 ? "Решимость достигнута · остановить Дио" : `Нужна решимость ${state.resolve} / 3`;
  const mercyButton = document.querySelector('[data-action="mercy"]');
  mercyButton.classList.toggle("is-locked", state.resolve < 3);
  mercyButton.setAttribute("aria-label", state.resolve >= 3 ? "Пощадить Дио" : `Пощада заблокирована. Решимость ${state.resolve} из 3`);
}

function updateUI() {
  const phaseNames = {
    command: "ТВОЙ ХОД",
    act: "ДЕЙСТВИЕ",
    item: "РЮКЗАК",
    timing: "ПОЙМАЙ МОМЕНТ",
    dodge: "АТАКА ДИО",
    victory: "СХВАТКА ЗАВЕРШЕНА",
    defeat: "ТЫ ПОВЕРЖЕН",
  };
  phaseBadge.innerHTML = `<span class="phase-dot"></span> ${phaseNames[state.phase] || "ТВОЙ ХОД"}`;
  phaseBadge.classList.toggle("is-danger", state.phase === "dodge" || state.phase === "defeat");
  phaseBadge.classList.toggle("is-safe", state.phase === "victory");
  messageText.textContent = state.message;

  const isCommand = state.phase === "command";
  const isChoice = state.phase === "act" || state.phase === "item";
  commandMenu.hidden = !isCommand;
  choiceMenu.hidden = !isChoice;
  timingPanel.hidden = state.phase !== "timing";
  dodgePanel.hidden = state.phase !== "dodge";
  resultPanel.hidden = state.phase !== "victory" && state.phase !== "defeat";
  sceneResult.hidden = state.phase !== "victory" && state.phase !== "defeat";

  if (isCommand) {
    dialogueLabel.textContent = "ХРОНИКА КАИРА";
    commandOverline.innerHTML = `ХОД ${String(state.turn).padStart(2, "0")} <i>·</i> ВЫБЕРИ ДЕЙСТВИЕ`;
    commandTitle.textContent = "Твой ход, Джотаро.";
    commandHint.textContent = "Стрелки — выбор · Z / Enter — подтвердить";
    document.querySelectorAll(".command-button").forEach((button, index) => {
      button.classList.toggle("is-selected", index === state.selectedAction);
    });
  } else if (isChoice) {
    dialogueLabel.textContent = state.phase === "act" ? "ТАКТИКА · ДЕЙСТВИЕ" : "СНАРЯЖЕНИЕ · ПРЕДМЕТ";
    commandOverline.innerHTML = state.phase === "act" ? "ТАКТИКА <i>·</i> ПРОЧИТАЙ ПРОТИВНИКА" : "РЮКЗАК <i>·</i> ВЫБЕРИ ПРЕДМЕТ";
    commandTitle.textContent = state.phase === "act" ? "Не обязательно бить." : "В пути ещё пригодится.";
    commandHint.textContent = "↑ ↓ — выбор · Z — использовать · X — назад";
    updateChoiceSelection();
  } else if (state.phase === "timing") {
    dialogueLabel.textContent = "ОКНО ДЛЯ АТАКИ";
    commandOverline.innerHTML = "АТАКА <i>·</i> МОМЕНТ РЕШАЕТ ВСЁ";
    commandTitle.textContent = "Поймай золотую отметку.";
    commandHint.textContent = "Нажми Z / Enter или щёлкни по арене";
  } else if (state.phase === "dodge") {
    dialogueLabel.textContent = "ПРЕДУПРЕЖДЕНИЕ · THE WORLD";
    commandOverline.innerHTML = `АТАКА ${String(state.round).padStart(2, "0")} <i>·</i> НЕ СТОЙ НА МЕСТЕ`;
    commandTitle.textContent = "Избегай каждого ножа.";
    commandHint.textContent = "WASD / стрелки · или веди пальцем по арене";
    roundText.textContent = `АТАКА ${String(state.round).padStart(2, "0")}`;
  } else {
    dialogueLabel.textContent = state.phase === "victory" ? "СХВАТКА ЗАВЕРШЕНА" : "ХРОНИКА КАИРА";
    commandOverline.innerHTML = state.phase === "victory" ? "ЗВЁЗДНЫЙ ДОЛГ <i>·</i> ИСПОЛНЕН" : "ВРЕМЯ ОСТАНОВЛЕНО <i>·</i> ПОКА";
    commandTitle.textContent = state.phase === "victory" ? "Ты не отступил." : "История ещё не окончена.";
    commandHint.textContent = "Нажми кнопку, чтобы начать заново";
  }
  updateStatus();
}

function updateChoiceSelection() {
  [...choiceMenu.querySelectorAll(".choice-button")].forEach((button, index) => {
    button.classList.toggle("is-selected", index === state.selectedChoice);
  });
}

function enterChoices(mode) {
  state.phase = mode;
  state.selectedChoice = 0;
  state.choices = mode === "act" ? actChoices : [
    { id: "coffee", glyph: "▣", title: "ТЕРМОС ИЗ ДОРОГИ", detail: `+10 HP · осталось ${state.items.coffee}` },
    { id: "candy", glyph: "✧", title: "ФРУКТОВАЯ КОНФЕТА", detail: `+5 HP · осталось ${state.items.candy}` },
    { id: "back", glyph: "←", title: "ВЕРНУТЬСЯ", detail: "" },
  ];
  choiceMenu.replaceChildren();
  state.choices.forEach((choice, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `choice-button${choice.id === "back" ? " is-back" : ""}`;
    button.classList.toggle("is-selected", index === state.selectedChoice);
    button.dataset.choice = choice.id;
    const disabled = (choice.id === "coffee" && state.items.coffee <= 0)
      || (choice.id === "candy" && state.items.candy <= 0);
    button.disabled = disabled;
    if (disabled) button.classList.add("is-empty");

    const glyph = document.createElement("span");
    glyph.className = "choice-glyph";
    glyph.textContent = choice.glyph;
    const copy = document.createElement("span");
    copy.className = "choice-copy";
    const title = document.createElement("b");
    title.textContent = choice.title;
    copy.append(title);
    if (choice.detail) {
      const detail = document.createElement("small");
      detail.textContent = disabled ? "Закончился" : choice.detail;
      copy.append(detail);
    }
    const arrow = document.createElement("span");
    arrow.className = "choice-arrow";
    arrow.textContent = choice.id === "back" ? "" : "›";
    button.append(glyph, copy, arrow);
    button.addEventListener("click", () => {
      if (disabled) return;
      state.selectedChoice = index;
      updateChoiceSelection();
      chooseOption(choice.id);
    });
    choiceMenu.append(button);
  });
  setMessage(mode === "act" ? "Сила — не единственный ответ. Что заметит Джотаро?" : "Проверь припасы. Восстановление тоже часть битвы.");
  updateUI();
  playTone(510, 0.055, "sine");
}

function performAction(action) {
  if (state.phase !== "command") return;
  switch (action) {
    case "fight":
      state.timingClock = 0;
      state.timingPosition = 1;
      setMessage("Джотаро делает шаг вперёд. Поймай момент, чтобы усилить удар.");
      setPhase("timing");
      playTone(360, 0.075, "triangle");
      break;
    case "act":
      enterChoices("act");
      break;
    case "item":
      enterChoices("item");
      break;
    case "mercy":
      if (state.resolve >= 3) {
        finishGame("spared");
      } else {
        startEnemyTurn("Дио лишь усмехается. Он не собирается останавливаться — пока не сломлена его воля.");
      }
      break;
    default:
      break;
  }
}

function chooseOption(id) {
  if (id === "back") {
    state.phase = "command";
    setMessage("Дио следит за каждым движением. Выбирай свой следующий шаг.");
    updateUI();
    playTone(310, 0.045, "sine");
    return;
  }

  if (state.phase === "act") {
    if (id === "observe") {
      state.resolve = Math.min(3, state.resolve + 1);
      state.slowNext = true;
      const notes = [
        "Джотаро замечает ритм броска. Решимость растёт, а следующая волна будет медленнее.",
        "Движение Дио больше не кажется случайным. Ещё шаг — и он выдаст слабость.",
        "Ты читаешь каждое движение Дио. Путь к пощаде открыт — решимость полна.",
      ];
      startEnemyTurn(notes[state.resolve - 1]);
      return;
    }
    if (id === "taunt") {
      state.resolve = Math.min(3, state.resolve + 1);
      const text = state.resolve >= 3
        ? "«Твои позы не впечатляют». Улыбка Дио исчезает. Решимость полна — он колеблется."
        : "Джотаро бросает вызов. Дио отвечает яростным взглядом — решимость +1.";
      startEnemyTurn(text);
      return;
    }
    if (id === "guard") {
      state.guardNext = true;
      startEnemyTurn("Стар Платинум принимает ударную стойку. Следующее попадание будет слабее.");
    }
    return;
  }

  if (state.phase === "item") {
    const item = id === "coffee"
      ? { key: "coffee", heal: 10, name: "термос" }
      : id === "candy"
        ? { key: "candy", heal: 5, name: "конфету" }
        : null;
    if (!item || state.items[item.key] <= 0) return;
    if (state.hp >= MAX_HP) {
      setMessage("Джотаро и так полон сил. Предмет пока не нужен.");
      state.phase = "command";
      updateUI();
      return;
    }
    const before = state.hp;
    state.items[item.key] -= 1;
    state.hp = Math.min(MAX_HP, state.hp + item.heal);
    const healed = state.hp - before;
    startEnemyTurn(`Джотаро использует ${item.name} и восстанавливает ${healed} HP. Дио уже наступает.`);
  }
}

function resolveStrike() {
  if (state.phase !== "timing") return;
  const distance = Math.abs(state.timingPosition - 0.5);
  const damage = distance < 0.055 ? 13 : distance < 0.14 ? 9 : distance < 0.28 ? 6 : 3;
  state.enemyHp = Math.max(0, state.enemyHp - damage);
  playTone(distance < 0.14 ? 190 : 130, 0.13, "sawtooth");
  if (state.enemyHp <= 0) {
    setMessage(`Удар Стар Платинум попадает точно в цель. Дио теряет ${damage} HP — Каир встречает рассвет.`);
    finishGame("defeated-dio");
    return;
  }
  startEnemyTurn(`Удар наносит ${damage} урона. Дио отступает на полшага и отвечает своей атакой!`);
}

function startEnemyTurn(message) {
  state.round += 1;
  const mode = (state.round - 1) % 3;
  const configurations = [
    { maxShots: 10, interval: 0.48, name: "НОЖЕВОЙ ДОЖДЬ" },
    { maxShots: 10, interval: 0.48, name: "ПЕРЕКРЁСТНЫЙ БРОСОК" },
    { maxShots: 9, interval: 0.58, name: "ПРЕДЧУВСТВИЕ THE WORLD" },
  ];
  const config = configurations[mode];
  state.attack = {
    mode,
    name: config.name,
    maxShots: config.maxShots,
    interval: config.interval * (state.slowNext ? 1.13 : 1),
    speedFactor: state.slowNext ? 0.77 : 1,
    elapsed: 0,
    nextSpawn: state.slowNext ? 0.72 : 0.5,
    spawned: 0,
  };
  state.slowNext = false;
  state.bullets = [];
  state.player.x = (ARENA.left + ARENA.right) / 2;
  state.player.y = ARENA.bottom - 25;
  state.player.invulnerability = 0;
  state.guardActive = state.guardNext;
  state.guardNext = false;
  setMessage(message || `Дио использует: ${config.name}. Найди безопасный путь в арене.`);
  state.phase = "dodge";
  updateUI();
  playTone(230, 0.11, "sawtooth");
}

function spawnBullet() {
  const attack = state.attack;
  const speedScale = attack.speedFactor;
  let bullet;
  if (attack.mode === 0) {
    const x = ARENA.left + 26 + random() * (ARENA.right - ARENA.left - 52);
    bullet = {
      kind: "knife",
      x,
      y: ARENA.top - 8,
      vx: (random() - 0.5) * 27,
      vy: (148 + random() * 39) * speedScale,
      length: 17,
      width: 3.1,
    };
  } else if (attack.mode === 1) {
    const fromLeft = attack.spawned % 2 === 0;
    const x = fromLeft ? ARENA.left - 5 : ARENA.right + 5;
    const y = ARENA.top + 23 + random() * (ARENA.bottom - ARENA.top - 46);
    const direction = fromLeft ? 1 : -1;
    bullet = {
      kind: "knife",
      x,
      y,
      vx: direction * (145 + random() * 36) * speedScale,
      vy: (random() - 0.5) * 39,
      length: 18,
      width: 3.2,
    };
  } else {
    const edge = Math.floor(random() * 3);
    let x;
    let y;
    if (edge === 0) {
      x = ARENA.left + 20 + random() * (ARENA.right - ARENA.left - 40);
      y = ARENA.top - 8;
    } else {
      x = edge === 1 ? ARENA.left - 7 : ARENA.right + 7;
      y = ARENA.top + 24 + random() * (ARENA.bottom - ARENA.top - 48);
    }
    const dx = state.player.x - x;
    const dy = state.player.y - y;
    const length = Math.max(1, Math.hypot(dx, dy));
    const speed = (139 + random() * 24) * speedScale;
    bullet = {
      kind: "orb",
      x,
      y,
      vx: (dx / length) * speed,
      vy: (dy / length) * speed,
      radius: 6.3,
      color: attack.spawned % 2 === 0 ? "#d9a274" : "#e5b66b",
    };
  }
  state.bullets.push(bullet);
  attack.spawned += 1;
}

function finishEnemyTurn() {
  state.bullets = [];
  state.attack = null;
  state.guardActive = false;
  state.turn += 1;
  state.phase = "command";
  setMessage("Дио отступает, тяжело дыша. Теперь его движения читаются лучше — твой ход.");
  updateUI();
  playTone(470, 0.055, "sine");
}

function finishGame(result) {
  state.result = result;
  state.bullets = [];
  state.attack = null;
  state.phase = result === "defeat" ? "defeat" : "victory";
  if (result === "defeat") {
    setMessage("Время остановлено. Но звёздные крестоносцы не сдаются — попробуй изменить тактику.");
    sceneResultEyebrow.textContent = "ВРЕМЯ ОСТАНОВЛЕНО";
    sceneResultTitle.textContent = "ЕЩЁ НЕ КОНЕЦ";
    sceneResultSub.textContent = "ПЕРЕПИШИ ЭТУ НОЧЬ";
    resultTitle.textContent = "ДЖОТАРО ПОВЕРЖЕН";
    resultCopy.textContent = "Попробуй изучить атаки Дио и береги HP.";
    playTone(90, 0.3, "sine");
  } else if (result === "spared") {
    setMessage("Джотаро опускает кулак. На мгновение даже Дио не находит ответа — дорога к рассвету открыта.");
    sceneResultEyebrow.textContent = "РЕШИМОСТЬ ПОБЕДИЛА";
    sceneResultTitle.textContent = "БЕЗ ПОСЛЕДНЕГО УДАРА";
    sceneResultSub.textContent = "ОДНА СЕКУНДА ДО РАССВЕТА";
    resultTitle.textContent = "ДИО ОСТАНОВЛЕН";
    resultCopy.textContent = "Ты выбрал путь милосердия. Звёздные крестоносцы идут дальше.";
    playTone(650, 0.17, "sine");
  } else {
    setMessage("Удар Стар Платинум раскалывает тишину. Впервые за ночь Дио отступает — рассвет близко.");
    sceneResultEyebrow.textContent = "СХВАТКА ЗАВЕРШЕНА";
    sceneResultTitle.textContent = "РАССВЕТ БЛИЖЕ";
    sceneResultSub.textContent = "ЗВЁЗДНЫЕ КРЕСТОНОСЦЫ · ПОБЕДА";
    resultTitle.textContent = "ДИО ПОВЕРЖЕН";
    resultCopy.textContent = "Джотаро и его друзья пережили эту ночь в Каире.";
    playTone(720, 0.17, "triangle");
  }
  updateUI();
}

function updateDodge(delta) {
  const attack = state.attack;
  if (!attack) return;
  attack.elapsed += delta;

  let moveX = 0;
  let moveY = 0;
  if (heldKeys.has("arrowleft") || heldKeys.has("a")) moveX -= 1;
  if (heldKeys.has("arrowright") || heldKeys.has("d")) moveX += 1;
  if (heldKeys.has("arrowup") || heldKeys.has("w")) moveY -= 1;
  if (heldKeys.has("arrowdown") || heldKeys.has("s")) moveY += 1;
  if (moveX !== 0 || moveY !== 0) {
    const norm = Math.hypot(moveX, moveY) || 1;
    const speed = 224;
    state.player.x += (moveX / norm) * speed * delta;
    state.player.y += (moveY / norm) * speed * delta;
  }
  state.player.x = Math.max(ARENA.left + 14, Math.min(ARENA.right - 14, state.player.x));
  state.player.y = Math.max(ARENA.top + 15, Math.min(ARENA.bottom - 15, state.player.y));
  state.player.invulnerability = Math.max(0, state.player.invulnerability - delta);

  if (attack.spawned < attack.maxShots && attack.elapsed >= attack.nextSpawn) {
    spawnBullet();
    attack.nextSpawn += attack.interval;
  }

  for (let index = state.bullets.length - 1; index >= 0; index -= 1) {
    const bullet = state.bullets[index];
    bullet.x += bullet.vx * delta;
    bullet.y += bullet.vy * delta;
    const outside = bullet.x < ARENA.left - 28 || bullet.x > ARENA.right + 28
      || bullet.y < ARENA.top - 34 || bullet.y > ARENA.bottom + 34;
    if (outside) {
      state.bullets.splice(index, 1);
      continue;
    }
    const bulletRadius = bullet.kind === "orb" ? bullet.radius : 4.5;
    if (state.player.invulnerability <= 0 && Math.hypot(state.player.x - bullet.x, state.player.y - bullet.y) < bulletRadius + 8.5) {
      const damage = state.guardActive ? 1 : 3;
      state.guardActive = false;
      state.hp = Math.max(0, state.hp - damage);
      state.player.invulnerability = 0.78;
      state.bullets.splice(index, 1);
      setMessage(state.guardActive
        ? "Стар Платинум смягчает удар. Получен 1 урон — держись!"
        : "Нож задел Джотаро! Получен 3 урона — продолжай двигаться.");
      updateStatus();
      playTone(115, 0.12, "square");
      if (state.hp <= 0) {
        finishGame("defeat");
        return;
      }
    }
  }

  if (attack.spawned >= attack.maxShots && state.bullets.length === 0 && attack.elapsed > 2.4) {
    finishEnemyTurn();
  } else if (attack.elapsed > 13) {
    finishEnemyTurn();
  }
}

function update(delta) {
  state.worldTime += delta;
  if (state.phase === "timing") {
    state.timingClock += delta;
    state.timingPosition = (Math.sin(state.timingClock * 2.35 + Math.PI / 2) + 1) / 2;
  } else if (state.phase === "dodge") {
    updateDodge(delta);
  }
}

function loop(now) {
  const delta = Math.min((now - lastFrame) / 1000, 0.035);
  lastFrame = now;
  update(delta);
  drawScene(renderer, state, state.worldTime);
  animationFrame = requestAnimationFrame(loop);
}

function playTone(frequency, duration = 0.07, type = "sine") {
  if (!soundEnabled) return;
  try {
    audioContext ||= new (window.AudioContext || window.webkitAudioContext)();
    if (audioContext.state === "suspended") audioContext.resume();
    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();
    oscillator.type = type;
    oscillator.frequency.setValueAtTime(frequency, audioContext.currentTime);
    gain.gain.setValueAtTime(0.0001, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.075, audioContext.currentTime + 0.012);
    gain.gain.exponentialRampToValueAtTime(0.0001, audioContext.currentTime + duration);
    oscillator.connect(gain);
    gain.connect(audioContext.destination);
    oscillator.start();
    oscillator.stop(audioContext.currentTime + duration + 0.015);
  } catch (error) {
    console.warn("Audio is not available in this browser.", error);
  }
}

function restartGame() {
  state.phase = "command";
  state.message = "Пыль оседает на камнях. Дио преграждает путь — за твоей спиной друзья. Что будешь делать?";
  state.hp = MAX_HP;
  state.enemyHp = MAX_ENEMY_HP;
  state.resolve = 0;
  state.turn = 1;
  state.round = 0;
  state.selectedAction = 0;
  state.selectedChoice = 0;
  state.choices = [];
  state.items = { coffee: 1, candy: 2 };
  state.bullets = [];
  state.player = { x: 480, y: 415, invulnerability: 0 };
  state.timingClock = 0;
  state.timingPosition = 1;
  state.attack = null;
  state.guardNext = false;
  state.guardActive = false;
  state.slowNext = false;
  state.result = "";
  state.worldTime = 0;
  randomSeed = 19881203;
  heldKeys.clear();
  updateUI();
  playTone(530, 0.06, "sine");
}

function normalizeChoiceIndex(index) {
  const total = state.choices.length;
  if (total === 0) return 0;
  return (index + total) % total;
}

function moveChoice(direction) {
  if (!state.choices.length) return;
  let next = state.selectedChoice;
  if (direction === "left") next -= 1;
  if (direction === "right") next += 1;
  if (direction === "up") next -= 2;
  if (direction === "down") next += 2;
  next = normalizeChoiceIndex(next);
  let attempts = 0;
  while (state.choices[next] && ((state.choices[next].id === "coffee" && state.items.coffee <= 0) || (state.choices[next].id === "candy" && state.items.candy <= 0)) && attempts < state.choices.length) {
    next = normalizeChoiceIndex(next + 1);
    attempts += 1;
  }
  state.selectedChoice = next;
  updateChoiceSelection();
  playTone(420, 0.035, "sine");
}

function chooseSelectedChoice() {
  const choice = state.choices[state.selectedChoice];
  if (!choice) return;
  if ((choice.id === "coffee" && state.items.coffee <= 0) || (choice.id === "candy" && state.items.candy <= 0)) return;
  chooseOption(choice.id);
}

window.addEventListener("keydown", (event) => {
  const key = event.key.toLowerCase();
  const moveKeys = ["arrowleft", "arrowright", "arrowup", "arrowdown", "w", "a", "s", "d"];
  if (moveKeys.includes(key)) {
    event.preventDefault();
    heldKeys.add(key);
    if (state.phase === "command" && key.startsWith("arrow")) {
      const move = key.slice(5);
      if (move === "left") state.selectedAction = state.selectedAction % 2 === 1 ? state.selectedAction - 1 : state.selectedAction + 1;
      if (move === "right") state.selectedAction = state.selectedAction % 2 === 0 ? state.selectedAction + 1 : state.selectedAction - 1;
      if (move === "up" || move === "down") state.selectedAction = (state.selectedAction + 2) % 4;
      updateUI();
      playTone(420, 0.035, "sine");
    } else if ((state.phase === "act" || state.phase === "item") && key.startsWith("arrow")) {
      moveChoice(key.slice(5));
    }
    return;
  }
  if (event.repeat) return;

  if (state.phase === "dodge") {
    if (key === "escape") {
      event.preventDefault();
      // Intentionally keep the player in the active pattern; pausing would freeze bullets unfairly.
    }
    return;
  }

  if (state.phase === "timing" && (key === "z" || key === "enter" || key === " ")) {
    event.preventDefault();
    resolveStrike();
    return;
  }

  if (state.phase === "command") {
    const shortcuts = { "1": 0, "2": 1, "3": 2, "4": 3 };
    if (Object.hasOwn(shortcuts, key)) {
      state.selectedAction = shortcuts[key];
      performAction(COMMANDS[state.selectedAction]);
    } else if (key === "z" || key === "enter" || key === " ") {
      event.preventDefault();
      performAction(COMMANDS[state.selectedAction]);
    }
    return;
  }

  if (state.phase === "act" || state.phase === "item") {
    if (key === "escape" || key === "x") {
      state.phase = "command";
      setMessage("Дио следит за каждым движением. Выбирай свой следующий шаг.");
      updateUI();
    } else if (key === "z" || key === "enter" || key === " ") {
      event.preventDefault();
      chooseSelectedChoice();
    }
  }
});

window.addEventListener("keyup", (event) => heldKeys.delete(event.key.toLowerCase()));
window.addEventListener("blur", () => heldKeys.clear());

document.querySelectorAll(".command-button").forEach((button, index) => {
  button.addEventListener("mouseenter", () => {
    if (state.phase !== "command") return;
    state.selectedAction = index;
    document.querySelectorAll(".command-button").forEach((item, itemIndex) => item.classList.toggle("is-selected", itemIndex === index));
  });
  button.addEventListener("click", () => {
    state.selectedAction = index;
    performAction(button.dataset.action);
  });
});

document.querySelector("#strikeButton").addEventListener("click", resolveStrike);
document.querySelector("#resetButton").addEventListener("click", restartGame);
document.querySelector("#resultRestart").addEventListener("click", restartGame);

soundToggle.addEventListener("click", () => {
  soundEnabled = !soundEnabled;
  soundToggle.classList.toggle("is-on", soundEnabled);
  soundToggle.setAttribute("aria-label", soundEnabled ? "Выключить звуковые эффекты" : "Включить звуковые эффекты");
  soundToggle.title = `Звуковые эффекты: ${soundEnabled ? "включены" : "выключены"}`;
  if (soundEnabled) {
    playTone(580, 0.07, "sine");
  }
});

canvas.addEventListener("pointerdown", (event) => {
  if (state.phase === "timing") {
    resolveStrike();
    return;
  }
  if (state.phase !== "dodge") return;
  pointerHeld = true;
  canvas.setPointerCapture?.(event.pointerId);
  movePlayerToPointer(event);
});
canvas.addEventListener("pointermove", (event) => {
  if (pointerHeld && state.phase === "dodge") movePlayerToPointer(event);
});
window.addEventListener("pointerup", () => { pointerHeld = false; });

function movePlayerToPointer(event) {
  const bounds = canvas.getBoundingClientRect();
  const x = ((event.clientX - bounds.left) / bounds.width) * WIDTH;
  const y = ((event.clientY - bounds.top) / bounds.height) * HEIGHT;
  state.player.x = Math.max(ARENA.left + 14, Math.min(ARENA.right - 14, x));
  state.player.y = Math.max(ARENA.top + 15, Math.min(ARENA.bottom - 15, y));
}

canvas.style.touchAction = "none";
updateUI();
animationFrame = requestAnimationFrame(loop);

// Stop rendering if the tab is discarded; it resumes cleanly when the user returns.
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    cancelAnimationFrame(animationFrame);
    heldKeys.clear();
  } else {
    lastFrame = performance.now();
    animationFrame = requestAnimationFrame(loop);
  }
});
