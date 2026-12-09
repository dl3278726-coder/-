import './style.css';

const app = document.querySelector('#app');
const G = {
  hp: 40, maxHp: 40, enemyHp: 100, round: 0, phase: 'title',
  item: true, focused: 0, dialogueQueue: [], afterDialogue: null,
  dodgeStart: 0, dodgeDuration: 7200, lastSpawn: 0, bullets: [], rings: [],
  soul: { x: 50, y: 50 }, keys: new Set(), touchKeys: new Set(), raf: 0, lastTime: 0,
  attackStart: 0, attacked: false, standUsed: false
};

const scripts = {
  intro: [
    'Каир. Полночь. До рассвета осталось совсем немного.',
    'ДИО преградил тебе путь. Воздух стал тяжёлым — будто само время замерло.',
    'ДИО: Ты правда решил подойти ближе, Джотаро?',
    'ДЖОТАРО: Хватит болтать. Пора заканчивать.'
  ],
  hurt: ['* Удар достиг цели. Улыбка ДИО стала чуть менее уверенной.'],
  stand: ['STAR PLATINUM замечает едва заметное движение пальцев ДИО.', 'Следующая остановка времени будет короче. Твоё здоровье восстановлено.'],
  item: ['Ты выпил холодный кофе из банки.', 'Вкус ужасный. Но отступать уже поздно. Восстановлено 14 ОЗ.'],
  mercy: ['ДИО смотрит на протянутую руку и смеётся.', 'ДИО: Милосердие? Ты выбрал не того противника.'],
  final: ['ДИО: Невозможно... Ты двигался в остановленном времени?', 'ДЖОТАРО: Ты проиграл по одной причине.', 'Ты разозлил меня.']
};

function titleScreen() {
  cancelAnimationFrame(G.raf);
  app.innerHTML = `
    <main class="title-screen">
      <div class="sun"></div><div class="city"></div>
      <section class="title-wrap">
        <div class="eyebrow">ФАНАТСКИЙ ИГРОВОЙ ПРОТОТИП</div>
        <h1>STAR<br>DUST <span>ПОСЛЕДНЯЯ ОСТАНОВКА</span></h1>
        <p class="tagline">Одна ночь в Каире. Один враг между тобой и рассветом. Сохрани решимость — даже когда остановится время.</p>
        <button class="start-btn" id="start">▶ Начать бой</button><span class="help">НАУШНИКИ НЕ НУЖНЫ · WASD / СТРЕЛКИ</span>
      </section>
      <div class="grain"></div>
    </main>`;
  document.querySelector('#start').addEventListener('click', startGame);
}

function startGame() {
  Object.assign(G, { hp:40, enemyHp:100, round:0, phase:'dialogue', focused:0, item:true, standUsed:false, bullets:[], rings:[], attacked:false });
  renderGame();
  queueDialogue(scripts.intro, showActions);
}

function renderGame() {
  app.innerHTML = `
    <main class="game">
      <div class="topbar"><span>БИТВА 01 / КАИР</span><span>00:03 ДО РАССВЕТА</span></div>
      <section class="game-shell">
        <div class="enemy-stage">
          <div class="enemy-name">DIO</div>
          <div class="enemy" id="enemy"><div class="hair"></div><div class="face"></div><div class="body"></div></div>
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
  const prompts = [
    'ДИО неподвижен. Но его тень движется сама по себе.',
    'Вокруг ДИО дрожит золотой воздух.',
    'Часы на башне перестали тикать.',
    'ДИО тяжело дышит. Рассвет уже близко.'
  ];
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
    if(G.standUsed) return queueDialogue(['STAR PLATINUM уже собрал всю доступную информацию.'], beginDodge);
    G.standUsed=true; G.hp=Math.min(G.maxHp,G.hp+7); updateHUD(); return queueDialogue(scripts.stand, beginDodge);
  }
  if(action==='item') {
    if(!G.item) return queueDialogue(['Карман пуст. Осталась только смятая этикетка.'], beginDodge);
    G.item=false; G.hp=Math.min(G.maxHp,G.hp+14); updateHUD(); return queueDialogue(scripts.item, beginDodge);
  }
  queueDialogue(scripts.mercy, beginDodge);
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
  const panel=document.querySelector('#panel');
  panel.innerHTML=`<div class="dialogue">STAR PLATINUM наносит ${damage} урона!${accuracy>.82?' Критический удар!':''}</div>`;
  setTimeout(()=>{
    if(G.enemyHp<=0) victory();
    else queueDialogue(scripts.hurt, beginDodge);
  },700);
}

function beginDodge(){
  G.phase='dodge'; disableActions(true); G.bullets=[];G.rings=[];G.soul={x:50,y:55};
  G.dodgeDuration=Math.max(4600,7200-G.round*650); G.dodgeStart=performance.now();G.lastSpawn=0;G.lastTime=G.dodgeStart;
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
  const interval=Math.max(260,560-G.round*75);
  if(now-G.lastSpawn<interval)return; G.lastSpawn=now;
  const edge=Math.floor(Math.random()*4); let x,y,vx,vy;
  const speed=95+G.round*19;
  if(edge===0){x=Math.random()*w;y=-30;vx=(Math.random()-.5)*45;vy=speed}
  if(edge===1){x=w+20;y=Math.random()*h;vx=-speed;vy=(Math.random()-.5)*45}
  if(edge===2){x=Math.random()*w;y=h+30;vx=(Math.random()-.5)*45;vy=-speed}
  if(edge===3){x=-20;y=Math.random()*h;vx=speed;vy=(Math.random()-.5)*45}
  G.bullets.push({x,y,vx,vy,el:null,hit:false});
  if(G.round>0 && Math.random()<.18) G.rings.push({x:Math.random()*(w-60),y:Math.random()*(h-60),born:now,el:null,hit:false});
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
    if(!b.hit&&Math.hypot(b.x-G.soul.x,b.y-G.soul.y)<18){b.hit=true;takeDamage(G.round>=2?5:4);b.el.style.background='#ff365b'}
  });
  G.bullets=G.bullets.filter(b=>{const keep=b.x>-60&&b.x<w+60&&b.y>-60&&b.y<h+60;if(!keep)b.el?.remove();return keep});
  G.rings.forEach(r=>{
    if(!r.el){r.el=document.createElement('div');r.el.className='time-ring';battle.appendChild(r.el)}
    const age=now-r.born,scale=Math.max(.12,1-age/1600);r.el.style.left=r.x+'px';r.el.style.top=r.y+'px';r.el.style.transform=`scale(${scale})`;r.el.style.opacity=`${Math.min(1,scale*2)}`;
    if(!r.hit&&age>1250&&age<1600&&Math.hypot(r.x+26-G.soul.x,r.y+26-G.soul.y)<30){r.hit=true;takeDamage(6)}
  });
  G.rings=G.rings.filter(r=>{const keep=now-r.born<1650;if(!keep)r.el?.remove();return keep});
  if(G.hp<=0)return gameOver();
  if(now-G.dodgeStart>=G.dodgeDuration)return endDodge();
  G.raf=requestAnimationFrame(dodgeLoop);
}

function takeDamage(n){G.hp=Math.max(0,G.hp-n);updateHUD();const s=document.querySelector('#soul');if(s){s.animate([{opacity:0},{opacity:1},{opacity:0},{opacity:1}],{duration:380});}}
function endDodge(){cancelAnimationFrame(G.raf);G.round++;queueDialogue([G.round===1?'ДИО: Хорошо. Попробуй пережить следующую секунду.':G.round===2?'Мир вокруг вспыхивает золотом. Время снова движется.':'Тишина лопается, как стекло. Ты всё ещё стоишь.'],showActions);}
function victory(){G.phase='victory';disableActions(true);queueDialogue(scripts.final,()=>{G.phase='victory';document.querySelector('#panel').innerHTML='<div class="dialogue" style="color:#f7c53b">РАССВЕТ ПОБЕЖДАЕТ ТЬМУ.<br><span class="small-note">Нажми ENTER, чтобы сыграть снова.</span></div>';});}
function gameOver(){G.phase='gameover';cancelAnimationFrame(G.raf);document.querySelector('#panel').innerHTML='<div class="dialogue" style="color:#ff365b">ТВОЯ ДУША РАЗБИТА.<br><span class="small-note">Но путь ещё не окончен. Нажми ENTER.</span></div>';disableActions(true);}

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
