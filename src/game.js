import { createRenderer, drawScene } from "./renderer.js";
import { ENEMIES } from "./enemies.js";
import { ENEMY_ATTACKS } from "./attacks.js";
import { ATTACK_PROFILES } from "./attack-profiles.js";

const WIDTH = 960;
const HEIGHT = 540;
const ARENA = { left: 280, right: 680, top: 191, bottom: 467 };
const MAX_HP = 24;
const ATTACKS_PER_ENEMY = 5;
const INITIAL_ENEMY_INDEX = Math.max(0, ENEMIES.findIndex((enemy) => enemy.id === "dio"));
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
const playerNameText = document.querySelector("#playerName");
const playerStandText = document.querySelector("#playerStand");
const enemyMeter = document.querySelector("#enemyMeter");
const enemyHpText = document.querySelector("#enemyHpText");
const enemyNameText = document.querySelector("#enemyName");
const enemyRoleText = document.querySelector("#enemyRole");
const enemyCaption = document.querySelector("#enemyCaption");
const locationText = document.querySelector("#locationText");
const sceneEnemyIndex = document.querySelector("#sceneEnemyIndex");
const sceneEncounterNum = document.querySelector("#sceneEncounterNum");
const scenePartNum = document.querySelector("#scenePartNum");
const sceneEnemyStand = document.querySelector("#sceneEnemyStand");
const sceneEnemyName = document.querySelector("#sceneEnemyName");
const openRosterButton = document.querySelector("#openRoster");
const rosterCount = document.querySelector("#rosterCount");
const rosterOverlay = document.querySelector("#rosterOverlay");
const closeRosterButton = document.querySelector("#closeRoster");
const enemyGrid = document.querySelector("#enemyGrid");
const rosterPartTabs = [...document.querySelectorAll("[data-roster-part]")];
const rosterProgress = document.querySelector("#rosterProgress");
const nextEnemyButton = document.querySelector("#nextEnemyButton");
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
  enemyIndex: INITIAL_ENEMY_INDEX,
  enemyHp: ENEMIES[INITIAL_ENEMY_INDEX].hp,
  defeatedEnemies: new Set(),
  rosterPart: 3,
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

function currentEnemy() {
  return ENEMIES[state.enemyIndex];
}

function currentHero() {
  const part = currentEnemy().part;
  if (part === 5) return { name: "Джорно Джованна", stand: "Gold Experience" };
  if (part === 4) return { name: "Джоске Хигашиката", stand: "Crazy Diamond" };
  return { name: "Джотаро Куджо", stand: "Star Platinum" };
}

function updateRosterPartTabs() {
  const partCounts = new Map([3, 4, 5].map((part) => [
    String(part), ENEMIES.filter((enemy) => enemy.part === part).length,
  ]));
  rosterPartTabs.forEach((button) => {
    const filter = button.dataset.rosterPart;
    const selected = String(state.rosterPart) === filter;
    button.classList.toggle("is-active", selected);
    button.setAttribute("aria-pressed", String(selected));
    const count = button.querySelector("small");
    if (count) count.textContent = filter === "all" ? String(ENEMIES.length) : String(partCounts.get(filter) || 0);
  });
}

function renderEnemyRoster() {
  enemyGrid.replaceChildren();
  const visibleEnemies = state.rosterPart === "all"
    ? ENEMIES
    : ENEMIES.filter((enemy) => enemy.part === Number(state.rosterPart));
  visibleEnemies.forEach((enemy) => {
    const index = ENEMIES.indexOf(enemy);
    const partIndex = ENEMIES.filter((entry) => entry.part === enemy.part).findIndex((entry) => entry.id === enemy.id);
    const isCurrent = index === state.enemyIndex;
    const isDefeated = state.defeatedEnemies.has(enemy.id);
    const button = document.createElement("button");
    button.type = "button";
    button.className = `enemy-card${isCurrent ? " is-current" : ""}${isDefeated ? " is-defeated" : ""}`;
    button.style.setProperty("--enemy-color", enemy.color);
    button.setAttribute("aria-label", `Выбрать ${enemy.name}, часть ${enemy.part}, Stand ${enemy.stand}, ${enemy.hp} HP`);

    const mark = document.createElement("span");
    mark.className = "enemy-card-mark";
    mark.textContent = enemy.style === "bird" ? "✧" : enemy.style === "sword" ? "⚔" : enemy.style === "cat" ? "◇" : enemy.style === "rat" ? "●" : enemy.name.slice(0, 1);
    const copy = document.createElement("span");
    copy.className = "enemy-card-copy";
    const name = document.createElement("b");
    name.className = "enemy-card-name";
    name.textContent = `${String(partIndex + 1).padStart(2, "0")} · ${enemy.name}`;
    const stand = document.createElement("span");
    stand.className = "enemy-card-stand";
    stand.textContent = enemy.stand;
    const meta = document.createElement("span");
    meta.className = "enemy-card-meta";
    meta.textContent = `P${enemy.part} · ${enemy.hp} HP · 5 АТАК · ${enemy.role}`;
    copy.append(name, stand, meta);
    const badge = document.createElement("span");
    badge.className = "enemy-card-badge";
    badge.textContent = isDefeated ? "ПОБЕЖДЁН" : isCurrent ? "ВЫБРАН" : "БОЙ";
    button.append(mark, copy, badge);
    button.addEventListener("click", () => {
      startEnemyBattle(index);
      closeEnemyRoster();
    });
    enemyGrid.append(button);
  });
}

function setRosterPart(filter) {
  state.rosterPart = filter === "all" ? "all" : Number(filter);
  updateRosterPartTabs();
  renderEnemyRoster();
}

function openEnemyRoster() {
  if (["timing", "dodge", "act", "item"].includes(state.phase)) return;
  state.rosterPart = currentEnemy().part;
  updateRosterPartTabs();
  renderEnemyRoster();
  rosterOverlay.hidden = false;
  closeRosterButton.focus();
}

function closeEnemyRoster() {
  rosterOverlay.hidden = true;
  openRosterButton.focus();
}

function startEnemyBattle(index) {
  state.enemyIndex = Math.max(0, Math.min(ENEMIES.length - 1, index));
  state.rosterPart = currentEnemy().part;
  updateRosterPartTabs();
  state.phase = "command";
  state.message = currentEnemy().intro;
  state.hp = MAX_HP;
  state.enemyHp = currentEnemy().hp;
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
  randomSeed = 19881203 + state.enemyIndex * 131;
  heldKeys.clear();
  updateUI();
  playTone(530, 0.06, "sine");
}

function nextEnemyBattle() {
  startEnemyBattle((state.enemyIndex + 1) % ENEMIES.length);
}

const heldKeys = new Set();
let randomSeed = 19881203;
let lastFrame = performance.now();
let pointerHeld = false;
let soundEnabled = false;
let audioContext = null;
let animationFrame = 0;

const actChoices = [
  { id: "observe", glyph: "◉", title: "ПРОСЛЕДИТЬ РИТМ", detail: "Решимость +1 · замедлить волну" },
  { id: "taunt", glyph: "↗", title: "БРОСИТЬ ВЫЗОВ", detail: "Пошатнуть уверенность · +1" },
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
  const enemy = currentEnemy();
  const hero = currentHero();
  const partEnemies = ENEMIES.filter((entry) => entry.part === enemy.part);
  const encounterIndex = partEnemies.findIndex((entry) => entry.id === enemy.id) + 1;
  playerMeter.style.width = `${Math.max(0, (state.hp / MAX_HP) * 100)}%`;
  playerHpText.textContent = `${state.hp} / ${MAX_HP}`;
  playerNameText.textContent = hero.name.toUpperCase();
  playerStandText.textContent = `${hero.stand.toUpperCase()} · LV 01`;
  enemyMeter.style.width = `${Math.max(0, (state.enemyHp / enemy.hp) * 100)}%`;
  enemyHpText.textContent = `${state.enemyHp} / ${enemy.hp}`;
  enemyNameText.textContent = enemy.name;
  enemyRoleText.textContent = enemy.role;
  enemyCaption.textContent = `«${enemy.stand}» · 5 РАЗНЫХ АТАК`;
  locationText.textContent = enemy.location;
  sceneEnemyIndex.textContent = String(encounterIndex).padStart(2, "0");
  sceneEncounterNum.textContent = String(encounterIndex).padStart(2, "0");
  scenePartNum.textContent = String(enemy.part);
  sceneEnemyStand.textContent = enemy.stand.toUpperCase();
  sceneEnemyName.textContent = enemy.name.toUpperCase();
  rosterCount.textContent = `P${enemy.part} · ${String(encounterIndex).padStart(2, "0")}/${partEnemies.length}`;
  rosterProgress.textContent = `ПОБЕЖДЕНО ${state.defeatedEnemies.size} / ${ENEMIES.length}`;
  openRosterButton.disabled = ["timing", "dodge", "act", "item"].includes(state.phase);
  openRosterButton.setAttribute("aria-label", `Открыть каталог противников. Выбран ${enemy.name}, часть ${enemy.part}, ${encounterIndex} из ${partEnemies.length}`);
  resolveText.textContent = `${state.resolve} / 3`;
  document.querySelector("#resolvePips").setAttribute("aria-label", `Решимость: ${state.resolve} из 3`);
  resolvePips.forEach((pip, index) => pip.classList.toggle("is-filled", index < state.resolve));
  mercySub.textContent = state.resolve >= 3 ? "Решимость достигнута · пощадить" : `Нужна решимость ${state.resolve} / 3`;
  const mercyButton = document.querySelector('[data-action="mercy"]');
  mercyButton.classList.toggle("is-locked", state.resolve < 3);
  mercyButton.setAttribute("aria-label", state.resolve >= 3 ? `Пощадить: ${enemy.name}` : `Пощада заблокирована. Решимость ${state.resolve} из 3`);
}
function updateUI() {
  const phaseNames = {
    command: "ТВОЙ ХОД",
    act: "ДЕЙСТВИЕ",
    item: "РЮКЗАК",
    timing: "ПОЙМАЙ МОМЕНТ",
    dodge: "АТАКА ПРОТИВНИКА",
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
  nextEnemyButton.hidden = state.phase !== "victory";

  if (isCommand) {
    dialogueLabel.textContent = `ХРОНИКА · ${currentEnemy().stand.toUpperCase()}`;
    commandOverline.innerHTML = `ХОД ${String(state.turn).padStart(2, "0")} <i>·</i> ВЫБЕРИ ДЕЙСТВИЕ`;
    commandTitle.textContent = `Твой ход против ${currentEnemy().name}.`;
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
    dialogueLabel.textContent = `ПРЕДУПРЕЖДЕНИЕ · ${currentEnemy().stand.toUpperCase()}`;
    commandOverline.innerHTML = `АТАКА ${String((state.attack?.index ?? 0) + 1).padStart(2, "0")} / 05 <i>·</i> ${state.attack?.name || currentEnemy().stand}`;
    commandTitle.textContent = "Уклоняйся от атаки.";
    commandHint.textContent = "WASD / стрелки · или веди пальцем по арене";
    roundText.textContent = `${String((state.attack?.index ?? 0) + 1).padStart(2, "0")} / 05`;
  } else {
    dialogueLabel.textContent = state.phase === "victory" ? "СХВАТКА ЗАВЕРШЕНА" : `ПРОТИВНИК · ${currentEnemy().stand.toUpperCase()}`;
    commandOverline.innerHTML = state.phase === "victory" ? "ЗВЁЗДНЫЙ ДОЛГ <i>·</i> ИСПОЛНЕН" : "СХВАТКА <i>·</i> ПОПРОБУЙ ЕЩЁ РАЗ";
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
  const hero = currentHero();
  state.choices = mode === "act" ? actChoices.map((choice) => choice.id === "guard"
    ? { ...choice, title: `ПРИЗВАТЬ ${hero.stand.toUpperCase()}` }
    : choice) : [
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
  setMessage(mode === "act" ? `Сила — не единственный ответ. Что заметит ${hero.name}?` : "Проверь припасы. Восстановление тоже часть битвы.");
  updateUI();
  playTone(510, 0.055, "sine");
}

function performAction(action) {
  if (state.phase !== "command") return;
  switch (action) {
    case "fight":
      state.timingClock = 0;
      state.timingPosition = 1;
      setMessage(`${currentHero().name} делает шаг вперёд. Поймай момент, чтобы усилить удар.`);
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
        startEnemyTurn(`${currentEnemy().name} не собирается останавливаться — пока не сломлена его воля.`);
      }
      break;
    default:
      break;
  }
}

function chooseOption(id) {
  if (id === "back") {
    state.phase = "command";
    setMessage(`${currentEnemy().name} следит за каждым движением. Выбирай следующий шаг.`);
    updateUI();
    playTone(310, 0.045, "sine");
    return;
  }

  if (state.phase === "act") {
    if (id === "observe") {
      state.resolve = Math.min(3, state.resolve + 1);
      state.slowNext = true;
      const enemy = currentEnemy();
      const notes = [
        `${currentHero().name} замечает ритм ${enemy.stand}. Решимость растёт, следующая волна будет медленнее.`,
        `Движения ${enemy.name} больше не кажутся случайными. Ещё шаг — и откроется слабость.`,
        `Ты читаешь каждый приём ${enemy.name}. Путь к пощаде открыт — решимость полна.`,
      ];
      startEnemyTurn(notes[state.resolve - 1]);
      return;
    }
    if (id === "taunt") {
      state.resolve = Math.min(3, state.resolve + 1);
      const text = state.resolve >= 3
        ? `${currentEnemy().name} теряет самообладание. Решимость полна — противник колеблется.`
        : `${currentHero().name} бросает вызов. ${currentEnemy().name} отвечает яростным взглядом — решимость +1.`;
      startEnemyTurn(text);
      return;
    }
    if (id === "guard") {
      state.guardNext = true;
      startEnemyTurn(`${currentHero().stand} принимает ударную стойку. Следующее попадание будет слабее.`);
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
      setMessage(`${currentHero().name} и так полон сил. Предмет пока не нужен.`);
      state.phase = "command";
      updateUI();
      return;
    }
    const before = state.hp;
    state.items[item.key] -= 1;
    state.hp = Math.min(MAX_HP, state.hp + item.heal);
    const healed = state.hp - before;
    startEnemyTurn(`${currentHero().name} использует ${item.name} и восстанавливает ${healed} HP. ${currentEnemy().name} уже наступает.`);
  }
}

function resolveStrike() {
  if (state.phase !== "timing") return;
  const enemy = currentEnemy();
  const distance = Math.abs(state.timingPosition - 0.5);
  const damage = distance < 0.055 ? 13 : distance < 0.14 ? 9 : distance < 0.28 ? 6 : 3;
  state.enemyHp = Math.max(0, state.enemyHp - damage);
  playTone(distance < 0.14 ? 190 : 130, 0.13, "sawtooth");
  if (state.enemyHp <= 0) {
    setMessage(`Удар ${currentHero().stand} попадает точно в цель. ${enemy.name} теряет ${damage} HP.`);
    finishGame("defeated-enemy");
    return;
  }
  startEnemyTurn(`Удар наносит ${damage} урона. ${enemy.name} отступает и отвечает атакой ${enemy.stand}!`);
}

function startEnemyTurn(message) {
  state.round += 1;
  const enemy = currentEnemy();
  const attacks = ENEMY_ATTACKS[enemy.id];
  if (!attacks || attacks.length !== ATTACKS_PER_ENEMY) {
    throw new Error(`${enemy.name} must have exactly ${ATTACKS_PER_ENEMY} attacks.`);
  }
  const profile = ATTACK_PROFILES[enemy.id];
  if (!profile) throw new Error(`${enemy.name} is missing its Stand-specific attack profile.`);
  const attackIndex = (state.round - 1) % ATTACKS_PER_ENEMY;
  const move = attacks[attackIndex];
  const configurations = {
    rain: { mode: 0, maxShots: 10, interval: 0.48 },
    cross: { mode: 1, maxShots: 10, interval: 0.48 },
    aim: { mode: 2, maxShots: 9, interval: 0.58 },
    burst: { mode: 3, maxShots: 5, interval: 0.84 },
    sweep: { mode: 4, maxShots: 8, interval: 0.59 },
  };
  const config = configurations[move.pattern] || configurations.rain;
  state.attack = {
    mode: config.mode,
    pattern: move.pattern,
    index: attackIndex,
    name: move.name,
    description: move.description,
    profile,
    maxShots: config.maxShots,
    interval: config.interval * (state.slowNext ? 1.13 : 1),
    speedFactor: profile.speed * (state.slowNext ? 0.77 : 1),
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
  const attackReport = `${move.name}: ${move.description}`;
  setMessage(message ? `${message} ${attackReport}` : `${enemy.name} использует ${attackReport}`);
  state.phase = "dodge";
  updateUI();
  playTone(230, 0.11, "sawtooth");
}

function spawnBullet() {
  const attack = state.attack;
  const enemy = currentEnemy();
  const profile = attack.profile;
  const speedScale = attack.speedFactor;
  const intentX = Number(heldKeys.has("arrowright") || heldKeys.has("d"))
    - Number(heldKeys.has("arrowleft") || heldKeys.has("a"));
  const intentY = Number(heldKeys.has("arrowdown") || heldKeys.has("s"))
    - Number(heldKeys.has("arrowup") || heldKeys.has("w"));
  const intentLength = Math.hypot(intentX, intentY) || 1;
  const predictedX = Math.max(ARENA.left + 14, Math.min(ARENA.right - 14, state.player.x + (intentX / intentLength) * 96));
  const predictedY = Math.max(ARENA.top + 15, Math.min(ARENA.bottom - 15, state.player.y + (intentY / intentLength) * 96));
  const projectile = (kind, x, y, vx, vy, options = {}) => ({
    kind,
    visual: profile.visual,
    motion: profile.motion,
    x,
    y,
    vx,
    vy,
    baseVx: vx,
    baseVy: vy,
    radius: options.radius ?? profile.radius,
    bend: profile.bend,
    color: enemy.accent,
    age: 0,
    phase: random() * Math.PI * 2,
    originX: x,
    originY: y,
    targetX: predictedX,
    targetY: predictedY,
    ...options,
  });
  const orbAt = (x, y, vx, vy, radius = profile.radius) => projectile("orb", x, y, vx, vy, { radius });
  const knifeAt = (x, y, vx, vy, length, width) => projectile("knife", x, y, vx, vy, { length, width });

  if (attack.mode === 0) {
    const x = ARENA.left + 26 + random() * (ARENA.right - ARENA.left - 52);
    state.bullets.push(knifeAt(
      x,
      ARENA.top - 8,
      (random() - 0.5) * 27,
      (148 + random() * 39) * speedScale,
      17,
      3.1,
    ));
  } else if (attack.mode === 1) {
    const fromLeft = attack.spawned % 2 === 0;
    const x = fromLeft ? ARENA.left - 5 : ARENA.right + 5;
    const y = ARENA.top + 23 + random() * (ARENA.bottom - ARENA.top - 46);
    const direction = fromLeft ? 1 : -1;
    state.bullets.push(knifeAt(
      x,
      y,
      direction * (145 + random() * 36) * speedScale,
      (random() - 0.5) * 39,
      18,
      3.2,
    ));
  } else if (attack.mode === 3) {
    const fromLeft = attack.spawned % 2 === 0;
    const x = fromLeft ? ARENA.left - 5 : ARENA.right + 5;
    const y = ARENA.top + 40 + random() * (ARENA.bottom - ARENA.top - 80);
    const baseAngle = Math.atan2(state.player.y - y, state.player.x - x);
    const speed = (112 + random() * 20) * speedScale;
    for (const spread of [-0.34, 0, 0.34]) {
      const angle = baseAngle + spread;
      state.bullets.push(orbAt(x, y, Math.cos(angle) * speed, Math.sin(angle) * speed));
    }
  } else if (attack.mode === 4) {
    const fromLeft = attack.spawned % 2 === 0;
    const x = fromLeft ? ARENA.left - 7 : ARENA.right + 7;
    const y = ARENA.top + 28 + ((attack.spawned * 47) % (ARENA.bottom - ARENA.top - 56));
    state.bullets.push(knifeAt(
      x,
      y,
      (fromLeft ? 1 : -1) * 125 * speedScale,
      0,
      20,
      3.5,
    ));
  } else {
    const edge = Math.floor(random() * 3);
    const x = edge === 0
      ? ARENA.left + 20 + random() * (ARENA.right - ARENA.left - 40)
      : edge === 1 ? ARENA.left - 7 : ARENA.right + 7;
    const y = edge === 0
      ? ARENA.top - 8
      : ARENA.top + 24 + random() * (ARENA.bottom - ARENA.top - 48);
    const dx = state.player.x - x;
    const dy = state.player.y - y;
    const length = Math.max(1, Math.hypot(dx, dy));
    const speed = (139 + random() * 24) * speedScale;
    state.bullets.push(orbAt(x, y, (dx / length) * speed, (dy / length) * speed));
  }
  attack.spawned += 1;
}

function finishEnemyTurn() {
  state.bullets = [];
  state.attack = null;
  state.guardActive = false;
  state.turn += 1;
  state.phase = "command";
  setMessage(`${currentEnemy().name} отступает. Теперь его движения читаются лучше — твой ход.`);
  updateUI();
  playTone(470, 0.055, "sine");
}

function finishGame(result) {
  const enemy = currentEnemy();
  const hero = currentHero();
  const route = enemy.part === 5
    ? "пути через Италию к Колизею"
    : enemy.part === 4 ? "улицам Морио" : "маршруту к Египту";
  state.result = result;
  state.bullets = [];
  state.attack = null;
  state.phase = result === "defeat" ? "defeat" : "victory";
  if (result !== "defeat") state.defeatedEnemies.add(enemy.id);
  if (result === "defeat") {
    setMessage(`Атака ${enemy.stand} повергла ${hero.name}. Попробуй другую тактику и возвращайся.`);
    sceneResultEyebrow.textContent = "ХОД ПРОТИВНИКА";
    sceneResultTitle.textContent = "ЕЩЁ НЕ КОНЕЦ";
    sceneResultSub.textContent = "ПЕРЕПИШИ ЭТУ БИТВУ";
    resultTitle.textContent = `${hero.name.toUpperCase()} ПОВЕРЖЕН`;
    resultCopy.textContent = `Изучи приёмы ${enemy.name} и береги HP.`;
    playTone(90, 0.3, "sine");
  } else if (result === "spared") {
    setMessage(`${hero.name} опускает кулак. ${enemy.name} остановлен — путь продолжается.`);
    sceneResultEyebrow.textContent = "РЕШИМОСТЬ ПОБЕДИЛА";
    sceneResultTitle.textContent = "БЕЗ ПОСЛЕДНЕГО УДАРА";
    sceneResultSub.textContent = `${enemy.stand.toUpperCase()} · ПОЩАДА`;
    resultTitle.textContent = `${enemy.name.toUpperCase()} ОСТАНОВЛЕН`;
    resultCopy.textContent = `Ты выбрал путь милосердия. Побеждено ${state.defeatedEnemies.size} из ${ENEMIES.length}.`;
    playTone(650, 0.17, "sine");
  } else {
    setMessage(`${hero.stand} побеждает ${enemy.name}. Ещё один шаг по ${route}.`);
    sceneResultEyebrow.textContent = "СХВАТКА ЗАВЕРШЕНА";
    sceneResultTitle.textContent = "ПРОТИВНИК ПОВЕРЖЕН";
    sceneResultSub.textContent = `${enemy.stand.toUpperCase()} · ПОБЕДА`;
    resultTitle.textContent = `${enemy.name.toUpperCase()} ПОВЕРЖЕН`;
    resultCopy.textContent = `Побеждено ${state.defeatedEnemies.size} из ${ENEMIES.length} врагов. Продолжай по маршруту.`;
    playTone(720, 0.17, "triangle");
  }
  nextEnemyButton.textContent = state.defeatedEnemies.size === ENEMIES.length ? "ПОВТОРИТЬ МАРШРУТ →" : "СЛЕДУЮЩИЙ ВРАГ →";
  updateUI();
}


function turnProjectileToward(bullet, targetX, targetY, delta, turnRate) {
  const speed = Math.max(75, Math.hypot(bullet.vx, bullet.vy));
  const angle = Math.atan2(bullet.vy, bullet.vx);
  const targetAngle = Math.atan2(targetY - bullet.y, targetX - bullet.x);
  const difference = Math.atan2(Math.sin(targetAngle - angle), Math.cos(targetAngle - angle));
  const nextAngle = angle + Math.max(-turnRate * delta, Math.min(turnRate * delta, difference));
  bullet.vx = Math.cos(nextAngle) * speed;
  bullet.vy = Math.sin(nextAngle) * speed;
}

function advanceProjectile(bullet, delta) {
  const motion = bullet.motion || "straight";
  const speed = Math.max(1, Math.hypot(bullet.vx, bullet.vy));
  const phase = bullet.phase || 0;

  if (motion === "time-stop") {
    if (bullet.age < 0.2) return false;
    if (!bullet.timeReleased) {
      bullet.vx *= 1.45;
      bullet.vy *= 1.45;
      bullet.timeReleased = true;
    }
  } else if (motion === "freeze") {
    if (bullet.frozen) return bullet.age >= bullet.frozenUntil;
    if (bullet.age > 0.36) {
      bullet.frozen = true;
      bullet.frozenUntil = bullet.age + 0.78;
      return false;
    }
  } else if (motion === "skip") {
    if (bullet.didSkip && bullet.age < bullet.skipUntil) return false;
    if (!bullet.didSkip && bullet.age > 0.36) {
      bullet.x += bullet.vx * 0.27;
      bullet.y += bullet.vy * 0.27;
      bullet.didSkip = true;
      bullet.skipUntil = bullet.age + 0.14;
      return false;
    }
  } else if (motion === "shrink") {
    bullet.radius = Math.max(2.2, bullet.radius - 2.4 * delta);
    const nextSpeed = Math.min(315, speed + 70 * delta);
    bullet.vx = (bullet.vx / speed) * nextSpeed;
    bullet.vy = (bullet.vy / speed) * nextSpeed;
  } else if (motion === "age") {
    bullet.vx *= Math.max(0.9, 1 - 0.07 * delta);
    bullet.vy *= Math.max(0.9, 1 - 0.07 * delta);
  } else if (motion === "phase") {
    if (bullet.age < 0.18) return false;
    if (bullet.age > 0.52 && !bullet.phaseStep) {
      bullet.x += Math.cos(phase) * 28;
      bullet.y += Math.sin(phase) * 18;
      bullet.phaseStep = true;
    }
  } else if (motion === "homing" || motion === "pull") {
    turnProjectileToward(bullet, state.player.x, state.player.y, delta, motion === "pull" ? 1.2 : 2.05);
  } else if (motion === "predict") {
    turnProjectileToward(bullet, bullet.targetX, bullet.targetY, delta, 1.1);
  } else if (motion === "spiral") {
    const angle = Math.atan2(bullet.vy, bullet.vx) + (Math.sin(phase) >= 0 ? 1 : -1) * 1.75 * delta;
    bullet.vx = Math.cos(angle) * speed;
    bullet.vy = Math.sin(angle) * speed;
  } else if (motion === "gravity") {
    bullet.vy = Math.min(260, bullet.vy + 125 * delta);
  } else if (motion === "accelerate") {
    const nextSpeed = Math.min(275, speed + 80 * delta);
    bullet.vx = (bullet.vx / speed) * nextSpeed;
    bullet.vy = (bullet.vy / speed) * nextSpeed;
  } else if (motion === "sine" || motion === "zigzag" || motion === "drift" || motion === "slide" || motion === "crawl") {
    const frequency = motion === "drift" ? 2.2 : motion === "crawl" ? 3.2 : 6.4;
    const raw = Math.sin(bullet.age * frequency + phase);
    const wave = motion === "zigzag" ? (2 / Math.PI) * Math.asin(raw) : raw;
    const offset = wave * (bullet.bend || 16);
    const previous = bullet.pathOffset || 0;
    const lateral = offset - previous;
    if (motion === "slide") bullet.y += lateral;
    else {
      const normalX = -bullet.vy / speed;
      const normalY = bullet.vx / speed;
      bullet.x += normalX * lateral;
      bullet.y += normalY * lateral;
    }
    bullet.pathOffset = offset;
  } else if (motion === "bounce") {
    bullet.x += bullet.vx * delta;
    bullet.y += bullet.vy * delta;
    if ((bullet.x < ARENA.left && bullet.vx < 0) || (bullet.x > ARENA.right && bullet.vx > 0)) bullet.vx *= -1;
    if ((bullet.y < ARENA.top && bullet.vy < 0) || (bullet.y > ARENA.bottom && bullet.vy > 0)) bullet.vy *= -1;
    return false;
  } else if (motion === "fold" && bullet.age > 0.48 && !bullet.folded) {
    [bullet.vx, bullet.vy] = [-bullet.vy, bullet.vx];
    bullet.folded = true;
  } else if (motion === "detonate") {
    if (bullet.exploding) {
      bullet.explosionAge += delta;
      bullet.radius = Math.min(43, bullet.radius + 92 * delta);
      return bullet.explosionAge > 0.46;
    }
    if (bullet.age > 0.66) {
      bullet.exploding = true;
      bullet.explosionAge = 0;
      bullet.radius = Math.max(7, bullet.radius);
      bullet.vx = 0;
      bullet.vy = 0;
      return false;
    }
  }

  bullet.x += bullet.vx * delta;
  bullet.y += bullet.vy * delta;
  return false;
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
    const speed = attack.profile.motion === "age" ? 154 : 224;
    state.player.x += (moveX / norm) * speed * delta;
    state.player.y += (moveY / norm) * speed * delta;
  }
  if (attack.profile.motion === "pull") {
    const pullX = (ARENA.left + ARENA.right) / 2;
    const pullY = ARENA.top + 42;
    const dx = pullX - state.player.x;
    const dy = pullY - state.player.y;
    const distance = Math.max(1, Math.hypot(dx, dy));
    const strength = currentEnemy().id === "vanilla-ice" ? 32 : 18;
    state.player.x += (dx / distance) * strength * delta;
    state.player.y += (dy / distance) * strength * delta;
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
    bullet.age = (bullet.age || 0) + delta;
    if (bullet.motion === "split" && bullet.age > 0.62 && !bullet.didSplit) {
      const angle = Math.atan2(bullet.vy, bullet.vx);
      const speed = Math.max(95, Math.hypot(bullet.vx, bullet.vy));
      bullet.didSplit = true;
      state.bullets.splice(index, 1);
      for (const spread of [-0.42, 0.42]) {
        const childAngle = angle + spread;
        const vx = Math.cos(childAngle) * speed;
        const vy = Math.sin(childAngle) * speed;
        state.bullets.push({
          ...bullet,
          kind: "orb",
          motion: "zigzag",
          age: 0,
          didSplit: true,
          exploding: false,
          radius: Math.max(3.4, bullet.radius * 0.72),
          vx,
          vy,
          baseVx: vx,
          baseVy: vy,
          phase: bullet.phase + spread,
          originX: bullet.x,
          originY: bullet.y,
        });
      }
      continue;
    }
    if (advanceProjectile(bullet, delta)) {
      state.bullets.splice(index, 1);
      continue;
    }
    const outside = bullet.x < ARENA.left - 28 || bullet.x > ARENA.right + 28
      || bullet.y < ARENA.top - 34 || bullet.y > ARENA.bottom + 34;
    if (outside) {
      state.bullets.splice(index, 1);
      continue;
    }
    const bulletRadius = bullet.radius ?? 4.5;
    const phaseHitWindow = bullet.motion !== "phase"
      || (bullet.age >= 0.18 && Math.floor(bullet.age * 17) % 2 === 1);
    const skipHitWindow = bullet.motion !== "skip"
      || !bullet.didSkip || bullet.age >= bullet.skipUntil;
    if (phaseHitWindow && skipHitWindow && state.player.invulnerability <= 0
      && Math.hypot(state.player.x - bullet.x, state.player.y - bullet.y) < bulletRadius + 8.5) {
      const guarded = state.guardActive;
      const damage = guarded ? 1 : 3;
      state.guardActive = false;
      state.hp = Math.max(0, state.hp - damage);
      state.player.invulnerability = 0.78;
      state.bullets.splice(index, 1);
      setMessage(guarded
        ? `${currentHero().stand} смягчает удар. Получен 1 урон — держись!`
        : `Атака ${state.attack?.name || currentEnemy().stand} задела ${currentHero().name}! Получен 3 урона — продолжай двигаться.`);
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
  drawScene(renderer, state, state.worldTime, currentEnemy());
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
  startEnemyBattle(state.enemyIndex);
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
  if (!rosterOverlay.hidden) {
    if (key === "escape") closeEnemyRoster();
    return;
  }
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
      setMessage(`${currentEnemy().name} следит за каждым движением. Выбирай свой следующий шаг.`);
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
openRosterButton.addEventListener("click", openEnemyRoster);
closeRosterButton.addEventListener("click", closeEnemyRoster);
rosterPartTabs.forEach((button) => button.addEventListener("click", () => setRosterPart(button.dataset.rosterPart)));
nextEnemyButton.addEventListener("click", nextEnemyBattle);
rosterOverlay.addEventListener("click", (event) => {
  if (event.target === rosterOverlay) closeEnemyRoster();
});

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
