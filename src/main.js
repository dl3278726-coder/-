import './style.css';

const app = document.querySelector('#app');
const G = {
  hp: 40, maxHp: 40, enemyHp: 100, round: 0, phase: 'title',
  item: true, focused: 0, dialogueQueue: [], afterDialogue: null,
  dodgeStart: 0, dodgeDuration: 7200, lastSpawn: 0, bullets: [], rings: [],
  soul: { x: 50, y: 50 }, keys: new Set(), touchKeys: new Set(), raf: 0, lastTime: 0,
  attackStart: 0, attacked: false, standUsed: false, enemyIndex: 0,
  player: { x: 60, y: 300 }, goal: { x: 700, y: 200 }, moveTarget: null
};

const enemies = [
  {
    id:'hol-horse', name:'ХОЛ ХОРС', hp:55, hair:'#e8e1c2', body:'#b77a2e', face:'#d7a47f', interval:580, speed:92, rings:.03, damage:3,
    intro:['Окраина Каира. Из переулка доносится щелчок револьвера.','ХОЛ ХОРС: Мой EMPEROR уже выбрал траекторию. От пули не убежишь!'],
    prompts:['Хол Хорс крутит револьвер на пальце.','Пуля EMPEROR меняет направление в воздухе.','Улыбка Хол Хорса становится натянутой.'],
    rounds:['ХОЛ ХОРС: Пуля — часть моего стенда!','EMPEROR снова берёт тебя на прицел.','Хол Хорс пятится к выходу из переулка.'],
    hurt:'STAR PLATINUM отбивает пулю и приближается к Хол Хорсу.', mercy:['ХОЛ ХОРС: Пощада? Сначала убери кулаки своего стенда!'],
    defeat:['ХОЛ ХОРС: Так нечестно... Я же всегда работаю в паре!','Путь в центр Каира открыт. Восстановлено 10 ОЗ.']
  },
  {
    id:'ndoul', name:'Н’ДУЛ', hp:65, hair:'#5c3926', body:'#c96b35', face:'#a96f51', interval:640, speed:82, rings:.46, damage:4,
    intro:['Пустыня затихает. Под песком что-то стремительно приближается.','Н’ДУЛ: GEB слышит каждый твой шаг. Тебе негде спрятаться.'],
    prompts:['Н’Дул слушает дрожь песка.','Водяной клинок GEB кружит под землёй.','Н’Дул поворачивает голову на звук твоего дыхания.'],
    rounds:['GEB вырывается из песка водяным копьём.','Н’ДУЛ: Я слышу биение твоего сердца.','Песок вокруг становится мокрым и тяжёлым.'],
    hurt:'Удар достигает Н’Дула раньше, чем GEB успевает вернуться.', mercy:['Н’ДУЛ: Моя верность господину ДИО сильнее страха.'],
    defeat:['Н’ДУЛ: Значит, твоя решимость звучит громче...','Ты продолжаешь путь. Восстановлено 10 ОЗ.']
  },
  {
    id:'darby', name:'Д’АРБИ', hp:70, hair:'#4b254f', body:'#46715a', face:'#c59372', interval:490, speed:108, rings:.12, damage:4,
    intro:['В прохладном казино тебя ждёт человек с колодой карт.','Д’АРБИ: Поставишь душу на один бой, Джотаро? GOOD!'],
    prompts:['Д’Арби прячет дрожащую руку под столом.','Фишки стучат, словно отсчитывают секунды.','Д’Арби пытается прочитать твоё лицо.'],
    rounds:['Д’АРБИ: Ты блефуешь... я это знаю!','Карты разлетаются острыми лезвиями.','Холодный пот выступает на лбу Д’Арби.'],
    hurt:'Д’Арби теряет фишки — и остатки самообладания.', mercy:['Д’АРБИ: Я принимаю только ставки, а не милосердие!'],
    defeat:['Д’АРБИ: Я... не могу сказать «принимаю»...','Души игроков освобождены. Восстановлено 10 ОЗ.']
  },
  {
    id:'vanilla-ice', name:'ВАНИЛЛА АЙС', hp:82, hair:'#cad4df', body:'#542c73', face:'#b88493', interval:430, speed:122, rings:.30, damage:5,
    intro:['Особняк ДИО. Коридор впереди исчезает в идеально чёрной сфере.','ВАНИЛЛА АЙС: CREAM сотрёт тебя из этого мира!'],
    prompts:['Ванилла Айс растворяется внутри CREAM.','Пустота пожирает стены и пол.','Из темноты доносится яростное дыхание.'],
    rounds:['Чёрная сфера несётся по непредсказуемой дуге.','ВАНИЛЛА АЙС: За господина ДИО!','Первый луч рассвета проникает в особняк.'],
    hurt:'STAR PLATINUM находит короткий миг, когда Ванилла Айс уязвим.', mercy:['ВАНИЛЛА АЙС: Я отдал господину ДИО даже свою жизнь!'],
    defeat:['ВАНИЛЛА АЙС: Моё бессмертие... почему оно исчезает?','Лестница на крышу свободна. Восстановлено 10 ОЗ.']
  },
  {
    id:'dio', name:'ДИО', hp:100, hair:'#f7c53b', body:'#d7aa2e', face:'#e4bc9a', interval:370, speed:135, rings:.34, damage:5,
    intro:['Каир. Полночь. До рассвета осталось совсем немного.','ДИО преградил тебе путь. Воздух стал тяжёлым — будто само время замерло.','ДИО: Ты правда решил подойти ближе, Джотаро?','ДЖОТАРО: Хватит болтать. Пора заканчивать.'],
    prompts:['ДИО неподвижен. Но его тень движется сама по себе.','Вокруг ДИО дрожит золотой воздух.','Часы на башне перестали тикать.','ДИО тяжело дышит. Рассвет уже близко.'],
    rounds:['ДИО: Хорошо. Попробуй пережить следующую секунду.','Мир вокруг вспыхивает золотом. Время снова движется.','Тишина лопается, как стекло. Ты всё ещё стоишь.'],
    hurt:'Удар достиг цели. Улыбка ДИО стала чуть менее уверенной.', mercy:['ДИО смотрит на протянутую руку и смеётся.','ДИО: Милосердие? Ты выбрал не того противника.'],
    defeat:['ДИО: Невозможно... Ты двигался в остановленном времени?','ДЖОТАРО: Ты проиграл по одной причине.','Ты разозлил меня.']
  }
];

const scripts = {
  item: ['Ты выпил холодный кофе из банки.', 'Вкус ужасный. Но отступать уже поздно. Восстановлено 14 ОЗ.'],
  final: ['РАССВЕТ ПОБЕЖДАЕТ ТЬМУ.']
};

const currentEnemy = () => enemies[G.enemyIndex];

function titleScreen() {
  cancelAnimationFrame(G.raf);
  app.innerHTML = `
    <main class="title-screen">
      <div class="sun"></div><div class="city"></div>
      <section class="title-wrap">
        <div class="eyebrow">ФАНАТСКИЙ ИГРОВОЙ ПРОТОТИП</div>
        <h1>STAR<br>DUST <span>ПОСЛЕДНЯЯ ОСТАНОВКА</span></h1>
        <p class="tagline">Одна ночь в Каире. Пять врагов между тобой и рассветом. Сохрани решимость — даже когда остановится время.</p>
        <button class="start-btn" id="start">▶ Начать путь</button><span class="help">5 БИТВ · УПРАВЛЕНИЕ ДУШОЙ</span>
      </section>
      <div class="grain"></div>
    </main>`;
  document.querySelector('#start').addEventListener('click', startGame);
}

function startGame() {
  Object.assign(G, { hp:40, enemyIndex:0, round:0, phase:'explore', focused:0, item:true, standUsed:false, bullets:[], rings:[], attacked:false });
  G.enemyHp = currentEnemy().hp;
  startExploration();
}

function startExploration() {
  cancelAnimationFrame(G.raf); G.phase='explore'; G.touchKeys.clear(); G.moveTarget=null;
  const enemy=currentEnemy();
  const places=['ОКРАИНА КАИРА','ПУСТЫНЯ','КАЗИНО Д’АРБИ','ОСОБНЯК ДИО','КРЫШИ КАИРА'];
  app.innerHTML=`<main class="explore-screen area-${enemy.id}">
    <div class="world-shell" id="world">
      <div class="world-road road-a"></div><div class="world-road road-b"></div>
      <div class="building b1"></div><div class="building b2"></div><div class="building b3"></div><div class="building b4"></div>
      <div class="world-top"><span>${places[G.enemyIndex]}</span><span>${G.enemyIndex+1} / ${enemies.length}</span></div>
      <div class="quest">НАЙДИ: <strong>${enemy.name}</strong><small>Коснись дороги или используй стрелки</small></div>
      <div class="enemy-marker" id="goal"><span>!</span><b>${enemy.name}</b></div>
      <div class="player-sprite" id="player"><div class="player-head"></div><div class="player-coat"></div><span>ДЖОТАРО</span></div>
      <div class="world-dpad" aria-label="Управление Джотаро">
        <button class="world-key up" data-key="arrowup">▲</button>
        <button class="world-key left" data-key="arrowleft">◀</button>
        <button class="world-key down" data-key="arrowdown">▼</button>
        <button class="world-key right" data-key="arrowright">▶</button>
      </div>
    </div><div class="grain"></div>
  </main>`;
  const world=document.querySelector('#world');
  G.player={x:Math.max(45,world.clientWidth*.1),y:Math.max(100,world.clientHeight*.68)};
  const goalPositions=[[.82,.24],[.82,.68],[.78,.32],[.84,.58],[.80,.22]];
  G.goal={x:world.clientWidth*goalPositions[G.enemyIndex][0],y:world.clientHeight*goalPositions[G.enemyIndex][1]};
  bindWorldControls(world); G.lastTime=performance.now(); G.raf=requestAnimationFrame(exploreLoop);
}

function bindWorldControls(world) {
  world.querySelectorAll('.world-key').forEach(button=>{
    const key=button.dataset.key;
    const press=event=>{event.preventDefault();event.stopPropagation();G.moveTarget=null;G.touchKeys.add(key);button.classList.add('pressed');button.setPointerCapture?.(event.pointerId)};
    const lift=event=>{event.preventDefault();event.stopPropagation();G.touchKeys.delete(key);button.classList.remove('pressed')};
    button.addEventListener('pointerdown',press);button.addEventListener('pointerup',lift);button.addEventListener('pointercancel',lift);button.addEventListener('lostpointercapture',lift);
  });
  world.addEventListener('pointerdown',event=>{
    if(event.target.closest('.world-dpad'))return;
    const rect=world.getBoundingClientRect();
    G.moveTarget={x:(event.clientX-rect.left)*world.clientWidth/rect.width,y:(event.clientY-rect.top)*world.clientHeight/rect.height};
  });
}

function exploreLoop(now) {
  if(G.phase!=='explore')return;
  const world=document.querySelector('#world'); if(!world)return;
  const dt=Math.min(.04,(now-G.lastTime)/1000);G.lastTime=now;
  let dx=0,dy=0;
  if(G.keys.has('arrowleft')||G.keys.has('a')||G.touchKeys.has('arrowleft'))dx--;
  if(G.keys.has('arrowright')||G.keys.has('d')||G.touchKeys.has('arrowright'))dx++;
  if(G.keys.has('arrowup')||G.keys.has('w')||G.touchKeys.has('arrowup'))dy--;
  if(G.keys.has('arrowdown')||G.keys.has('s')||G.touchKeys.has('arrowdown'))dy++;
  if(!dx&&!dy&&G.moveTarget){const tx=G.moveTarget.x-G.player.x,ty=G.moveTarget.y-G.player.y,dist=Math.hypot(tx,ty);if(dist>7){dx=tx/dist;dy=ty/dist}else G.moveTarget=null}
  if(dx&&dy&&!G.moveTarget){dx*=.707;dy*=.707}
  const moving=dx||dy,speed=165;
  G.player.x=Math.max(24,Math.min(world.clientWidth-28,G.player.x+dx*speed*dt));
  G.player.y=Math.max(72,Math.min(world.clientHeight-35,G.player.y+dy*speed*dt));
  const player=document.querySelector('#player'),goal=document.querySelector('#goal');
  if(player){player.style.transform=`translate(${G.player.x}px,${G.player.y}px)`;player.classList.toggle('walking',!!moving);player.classList.toggle('facing-left',dx<0)}
  if(goal)goal.style.transform=`translate(${G.goal.x}px,${G.goal.y}px)`;
  if(Math.hypot(G.player.x-G.goal.x,G.player.y-G.goal.y)<55)return startEncounter();
  G.raf=requestAnimationFrame(exploreLoop);
}

function startEncounter(){
  cancelAnimationFrame(G.raf);G.touchKeys.clear();G.round=0;G.standUsed=false;G.item=true;G.enemyHp=currentEnemy().hp;
  renderGame();queueDialogue(currentEnemy().intro,showActions);
}

function renderGame() {
  const enemy = currentEnemy();
  app.innerHTML = `
    <main class="game">
      <div class="topbar"><span>БИТВА ${String(G.enemyIndex+1).padStart(2,'0')} / ${enemies.length} · КАИР</span><span>${enemy.name}</span></div>
      <section class="game-shell">
        <div class="enemy-stage">
          <div class="enemy-name">${enemy.name}</div>
          <div class="enemy enemy-${enemy.id}" id="enemy" style="--enemy-hair:${enemy.hair};--enemy-body:${enemy.body};--enemy-face:${enemy.face}"><div class="hair"></div><div class="face"></div><div class="body"></div></div>
          <div class="enemy-hp" id="enemyHp">${G.enemyHp} / ${enemy.hp}</div>
        </div>
        <div class="hud">
          <div><div class="player-label">ДЖОТАРО</div><div class="lv">LV 17</div></div>
          <div class="hp-wrap"><div class="hp-meta"><span>ОЗ</span><span id="hpText">${G.hp} / ${G.maxHp}</span></div><div class="hp-bar"><div class="hp-fill" id="hpFill" style="width:${G.hp/G.maxHp*100}%"></div></div></div>
        </div>
        <div class="panel" id="panel"><div class="dialogue" id="dialogue">...</div></div>
        <div class="actions" id="actions">
          <button class="action" data-action="fight"><span>✦</span>БИТВА</button>
          <button class="action" data-action="stand"><span>◆</span>СТЕНД</button>
          <button class="action" data-action="item"><span>▣</span>ПРЕДМЕТ</button>
          <button class="action" data-action="mercy"><span>○</span>ПОЩАДА</button>
        </div>
      </section><div class="grain"></div>
    </main>`;
  document.querySelectorAll('.action').forEach((btn, i) => {
    btn.addEventListener('click', () => selectAction(btn.dataset.action));
    btn.addEventListener('mouseenter', () => { G.focused=i; updateActionFocus(); });
  });
  document.querySelector('#panel').addEventListener('click', advanceDialogue);
  updateHUD();
}

function queueDialogue(lines, callback) {
  G.phase = 'dialogue'; G.dialogueQueue = [...lines]; G.afterDialogue = callback;
  const panel = document.querySelector('#panel');
  if (panel && !document.querySelector('#dialogue')) panel.innerHTML = '<div class="dialogue" id="dialogue"></div>';
  disableActions(true); showNextLine();
}

function showNextLine() {
  const box = document.querySelector('#dialogue');
  if (!box) return;
  if (!G.dialogueQueue.length) {
    const cb = G.afterDialogue; G.afterDialogue = null; cb?.(); return;
  }
  box.innerHTML = `${G.dialogueQueue.shift()}<span class="continue">▼</span>`;
}

function advanceDialogue() { if (G.phase === 'dialogue') showNextLine(); }

function showActions() {
  G.phase='actions'; disableActions(false);
  document.querySelector('#dialogue').innerHTML = enemyPrompt();
  updateActionFocus();
}

function enemyPrompt() {
  const prompts = currentEnemy().prompts;
  return prompts[Math.min(G.round, prompts.length-1)];
}

function disableActions(disabled) {
  document.querySelectorAll('.action').forEach(b => b.disabled=disabled);
}
function updateActionFocus(){ document.querySelectorAll('.action').forEach((b,i)=>b.classList.toggle('active',i===G.focused && G.phase==='actions')); }
function updateHUD(){
  const f=document.querySelector('#hpFill'), t=document.querySelector('#hpText');
  if(f) f.style.width=`${Math.max(0,G.hp/G.maxHp*100)}%`;
  if(t) t.textContent=`${Math.max(0,G.hp)} / ${G.maxHp}`;
}

function selectAction(action) {
  if (G.phase !== 'actions') return;
  if(action==='fight') return beginAttack();
  if(action==='stand') {
    if(G.standUsed) return queueDialogue(['STAR PLATINUM уже изучил способности этого противника.'], beginDodge);
    G.standUsed=true; G.hp=Math.min(G.maxHp,G.hp+7); updateHUD(); return queueDialogue([`STAR PLATINUM анализирует движения: ${currentEnemy().name}.`,'Ты замечаешь ритм следующей атаки. Восстановлено 7 ОЗ.'], beginDodge);
  }
  if(action==='item') {
    if(!G.item) return queueDialogue(['Карман пуст. Осталась только смятая этикетка.'], beginDodge);
    G.item=false; G.hp=Math.min(G.maxHp,G.hp+14); updateHUD(); return queueDialogue(scripts.item, beginDodge);
  }
  queueDialogue(currentEnemy().mercy, beginDodge);
}

function beginAttack(){
  G.phase='attack'; G.attackStart=performance.now(); G.attacked=false; disableActions(true);
  const panel=document.querySelector('#panel');
  panel.innerHTML='<div class="battle-box" id="battle"><div class="attack-line"></div><div class="attack-cursor" id="cursor"></div><div class="small-note" style="position:absolute;bottom:15px;left:20px">ENTER / КЛИК — остановить</div></div>';
  panel.addEventListener('click', resolveAttack, {once:true});
  G.lastTime=performance.now(); G.raf=requestAnimationFrame(attackLoop);
}

function attackLoop(now){
  if(G.phase!=='attack')return;
  const p=((now-G.attackStart)%1500)/1500;
  const wave=p<.5?p*2:(1-p)*2;
  const cursor=document.querySelector('#cursor'); if(cursor)cursor.style.left=`calc(8% + ${wave*84}% - 3px)`;
  G.attackPosition=wave; G.raf=requestAnimationFrame(attackLoop);
}

function resolveAttack(){
  if(G.phase!=='attack'||G.attacked)return; G.attacked=true; cancelAnimationFrame(G.raf);
  const accuracy=1-Math.abs((G.attackPosition??0)-.5)*2;
  const damage=Math.round(10+accuracy*24); G.enemyHp=Math.max(0,G.enemyHp-damage);
  const enemy=document.querySelector('#enemy'); enemy?.classList.add('hit');
  setTimeout(()=>enemy?.classList.remove('hit'),400);
  const enemyHp=document.querySelector('#enemyHp'); if(enemyHp) enemyHp.textContent=`${G.enemyHp} / ${currentEnemy().hp}`;
  const panel=document.querySelector('#panel');
  panel.innerHTML=`<div class="dialogue">STAR PLATINUM наносит ${damage} урона!${accuracy>.82?' Критический удар!':''}</div>`;
  setTimeout(()=>{
    if(G.enemyHp<=0) victory();
    else queueDialogue([currentEnemy().hurt], beginDodge);
  },700);
}

function beginDodge(){
  G.phase='dodge'; disableActions(true); G.bullets=[];G.rings=[];G.soul={x:50,y:55};
  G.dodgeDuration=Math.max(4200,5600-G.round*350); G.dodgeStart=performance.now();G.lastSpawn=0;G.lastTime=G.dodgeStart;
  G.touchKeys.clear();
  document.querySelector('#panel').innerHTML=`<div class="battle-box" id="battle">
    <div class="soul" id="soul"></div>
    <div class="small-note dodge-hint">ДВИГАЙ ДУШУ ПАЛЬЦЕМ ИЛИ КНОПКАМИ</div>
    <div class="touch-dpad" aria-label="Управление душой">
      <button class="dpad up" data-key="arrowup" aria-label="Вверх">▲</button>
      <button class="dpad left" data-key="arrowleft" aria-label="Влево">◀</button>
      <button class="dpad down" data-key="arrowdown" aria-label="Вниз">▼</button>
      <button class="dpad right" data-key="arrowright" aria-label="Вправо">▶</button>
    </div>
  </div>`;
  bindTouchMovement();
  G.raf=requestAnimationFrame(dodgeLoop);
}

function bindTouchMovement() {
  const battle = document.querySelector('#battle');
  if (!battle) return;
  let pointerId = null;
  let lastX = 0;
  let lastY = 0;

  battle.addEventListener('pointerdown', (event) => {
    if (G.phase !== 'dodge') return;
    pointerId = event.pointerId;
    lastX = event.clientX;
    lastY = event.clientY;
    battle.setPointerCapture?.(pointerId);
    event.preventDefault();
  });

  battle.addEventListener('pointermove', (event) => {
    if (G.phase !== 'dodge' || event.pointerId !== pointerId) return;
    const rect = battle.getBoundingClientRect();
    const scaleX = battle.clientWidth / rect.width;
    const scaleY = battle.clientHeight / rect.height;
    G.soul.x = Math.max(14, Math.min(battle.clientWidth - 18, G.soul.x + (event.clientX - lastX) * scaleX));
    G.soul.y = Math.max(14, Math.min(battle.clientHeight - 18, G.soul.y + (event.clientY - lastY) * scaleY));
    lastX = event.clientX;
    lastY = event.clientY;
    event.preventDefault();
  });

  const release = (event) => {
    if (event.pointerId === pointerId) pointerId = null;
  };
  battle.addEventListener('pointerup', release);
  battle.addEventListener('pointercancel', release);

  battle.querySelectorAll('.dpad').forEach((button) => {
    const key = button.dataset.key;
    const press = (event) => {
      event.stopPropagation();
      event.preventDefault();
      G.touchKeys.add(key);
      button.classList.add('pressed');
      button.setPointerCapture?.(event.pointerId);
    };
    const lift = (event) => {
      event.stopPropagation();
      G.touchKeys.delete(key);
      button.classList.remove('pressed');
    };
    button.addEventListener('pointerdown', press);
    button.addEventListener('pointerup', lift);
    button.addEventListener('pointercancel', lift);
    button.addEventListener('lostpointercapture', lift);
  });
}

function spawnPattern(now, w, h){
  const foe=currentEnemy();
  const interval=Math.max(240,foe.interval-G.round*45);
  if(now-G.lastSpawn<interval)return; G.lastSpawn=now;
  const edge=Math.floor(Math.random()*4); let x,y,vx,vy;
  const speed=foe.speed+G.round*12;
  if(edge===0){x=Math.random()*w;y=-30;vx=(Math.random()-.5)*45;vy=speed}
  if(edge===1){x=w+20;y=Math.random()*h;vx=-speed;vy=(Math.random()-.5)*45}
  if(edge===2){x=Math.random()*w;y=h+30;vx=(Math.random()-.5)*45;vy=-speed}
  if(edge===3){x=-20;y=Math.random()*h;vx=speed;vy=(Math.random()-.5)*45}
  G.bullets.push({x,y,vx,vy,el:null,hit:false});
  if(Math.random()<foe.rings) G.rings.push({x:Math.random()*(w-60),y:Math.random()*(h-60),born:now,el:null,hit:false});
}

function dodgeLoop(now){
  if(G.phase!=='dodge')return;
  const battle=document.querySelector('#battle'); if(!battle)return;
  const w=battle.clientWidth,h=battle.clientHeight,dt=Math.min(.035,(now-G.lastTime)/1000);G.lastTime=now;
  const speed=135; let dx=0,dy=0;
  if(G.keys.has('arrowleft')||G.keys.has('a')||G.touchKeys.has('arrowleft'))dx--; if(G.keys.has('arrowright')||G.keys.has('d')||G.touchKeys.has('arrowright'))dx++;
  if(G.keys.has('arrowup')||G.keys.has('w')||G.touchKeys.has('arrowup'))dy--; if(G.keys.has('arrowdown')||G.keys.has('s')||G.touchKeys.has('arrowdown'))dy++;
  if(dx&&dy){dx*=.707;dy*=.707} G.soul.x=Math.max(14,Math.min(w-18,G.soul.x+dx*speed*dt));G.soul.y=Math.max(14,Math.min(h-18,G.soul.y+dy*speed*dt));
  const soul=document.querySelector('#soul');if(soul){soul.style.left=`${G.soul.x}px`;soul.style.top=`${G.soul.y}px`}
  spawnPattern(now,w,h);
  G.bullets.forEach(b=>{
    b.x+=b.vx*dt;b.y+=b.vy*dt;
    if(!b.el){b.el=document.createElement('div');b.el.className='bullet';battle.appendChild(b.el)}
    b.el.style.transform=`translate(${b.x}px,${b.y}px) rotate(${Math.atan2(b.vy,b.vx)*180/Math.PI+90}deg)`;
    if(!b.hit&&Math.hypot(b.x-G.soul.x,b.y-G.soul.y)<18){b.hit=true;takeDamage(currentEnemy().damage);b.el.style.background='#ff365b'}
  });
  G.bullets=G.bullets.filter(b=>{const keep=b.x>-60&&b.x<w+60&&b.y>-60&&b.y<h+60;if(!keep)b.el?.remove();return keep});
  G.rings.forEach(r=>{
    if(!r.el){r.el=document.createElement('div');r.el.className='time-ring';battle.appendChild(r.el)}
    const age=now-r.born,scale=Math.max(.12,1-age/1600);r.el.style.left=r.x+'px';r.el.style.top=r.y+'px';r.el.style.transform=`scale(${scale})`;r.el.style.opacity=`${Math.min(1,scale*2)}`;
    if(!r.hit&&age>1250&&age<1600&&Math.hypot(r.x+26-G.soul.x,r.y+26-G.soul.y)<30){r.hit=true;takeDamage(currentEnemy().damage+1)}
  });
  G.rings=G.rings.filter(r=>{const keep=now-r.born<1650;if(!keep)r.el?.remove();return keep});
  if(G.hp<=0)return gameOver();
  if(now-G.dodgeStart>=G.dodgeDuration)return endDodge();
  G.raf=requestAnimationFrame(dodgeLoop);
}

function takeDamage(n){G.hp=Math.max(0,G.hp-n);updateHUD();const s=document.querySelector('#soul');if(s){s.animate([{opacity:0},{opacity:1},{opacity:0},{opacity:1}],{duration:380});}}
function endDodge(){
  cancelAnimationFrame(G.raf); G.round++;
  const lines=currentEnemy().rounds;
  queueDialogue([lines[Math.min(G.round-1,lines.length-1)]],showActions);
}
function victory(){
  cancelAnimationFrame(G.raf); disableActions(true);
  const isFinal=G.enemyIndex===enemies.length-1;
  queueDialogue(currentEnemy().defeat,()=>isFinal?showEnding():advanceToNextEnemy());
}
function advanceToNextEnemy(){
  G.enemyIndex++; G.round=0; G.enemyHp=currentEnemy().hp; G.standUsed=false; G.item=true;
  G.hp=Math.min(G.maxHp,G.hp+10); G.focused=0;
  startExploration();
}
function showEnding(){
  G.phase='victory';
  document.querySelector('#panel').innerHTML='<div class="dialogue" style="color:#f7c53b">РАССВЕТ ПОБЕЖДАЕТ ТЬМУ.<br><span class="small-note">Все пять противников повержены.</span><br><button class="panel-btn" id="restart">СЫГРАТЬ СНОВА</button></div>';
  document.querySelector('#restart')?.addEventListener('click',startGame);
}
function gameOver(){
  G.phase='gameover';cancelAnimationFrame(G.raf);G.touchKeys.clear();
  document.querySelector('#panel').innerHTML='<div class="dialogue" style="color:#ff365b">ТВОЯ ДУША РАЗБИТА.<br><span class="small-note">Но путь ещё не окончен.</span><br><button class="panel-btn" id="retry">ПОВТОРИТЬ ПУТЬ</button></div>';
  document.querySelector('#retry')?.addEventListener('click',startGame);disableActions(true);
}

window.addEventListener('keydown',e=>{
  const k=e.key.toLowerCase();G.keys.add(k);
  if(['arrowup','arrowdown','arrowleft','arrowright',' ','enter'].includes(k))e.preventDefault();
  if(G.phase==='dialogue'&&(k==='enter'||k===' '))advanceDialogue();
  else if(G.phase==='attack'&&(k==='enter'||k===' '))resolveAttack();
  else if((G.phase==='gameover'||G.phase==='victory')&&(k==='enter'||k===' '))startGame();
  else if(G.phase==='actions'){
    if(k==='arrowleft'||k==='a')G.focused=(G.focused+3)%4;
    if(k==='arrowright'||k==='d')G.focused=(G.focused+1)%4;
    updateActionFocus();
    if(k==='enter'||k===' ')document.querySelectorAll('.action')[G.focused]?.click();
  }
});
window.addEventListener('keyup',e=>G.keys.delete(e.key.toLowerCase()));
window.addEventListener('blur',()=>G.keys.clear());

titleScreen();
