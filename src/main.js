import './style.css';

const app = document.querySelector('#app');
const G = {
  hp: 40, maxHp: 40, enemyHp: 100, round: 0, phase: 'title',
  item: true, focused: 0, dialogueQueue: [], afterDialogue: null,
  dodgeStart: 0, dodgeDuration: 7200, lastSpawn: 0, bullets: [], rings: [],
  soul: { x: 50, y: 50 }, keys: new Set(), touchKeys: new Set(), raf: 0, lastTime: 0,
  attackStart: 0, attacked: false, standUsed: false, enemyIndex: 0, patternCounter: 0,
  player: { x: 120, y: 850 }, goal: { x: 700, y: 200 }, moveTarget: null,
  worldWidth: 1800, worldHeight: 1100, camera: { x:0, y:0 }, areaZone: 0, zoneGoals: [],
  upgradePoints: 0, upgrades: { vitality:0, power:0, speed:0, defense:0 }, character:'jotaro',
  mobs:[], worldAttackReady:true, lastWorldHit:0
};

const makeEnemy = (id,name,stand,place,chapter,hp,colors,quote,stats={}) => ({
  id,name,stand,place,chapter,hp:450,originalHp:hp,
  hair:colors[0],body:colors[1],face:colors[2],
  interval:stats.interval ?? Math.max(390,620-hp*2),
  speed:stats.speed ?? 88+hp*.42,
  rings:stats.rings ?? .12,
  damage:stats.damage ?? (hp>72?5:4),
  intro:[`${place}. На пути появляется ${name}.`,`СТЕНД: ${stand}. ${quote}`],
  prompts:[`${name} готовит способность ${stand}.`,`Воздух вокруг вражеского стенда дрожит.`,`Противник понимает, что Джотаро не отступит.`],
  rounds:[`${stand} начинает новую атаку!`,`${name} пытается перехватить инициативу.`,`Твой стенд видит брешь в защите.`],
  hurt:`Твой стенд пробивает защиту ${stand}.`,
  mercy:[`${name}: Пощады не будет, пока действует воля ДИО!`],
  defeat:[`${name} больше не может продолжать бой.`,`Крестоносцы продолжают путь к Египту. Восстановлено 10 ОЗ.`]
});

const enemies = [
  makeEnemy('kakyoin','НОРИАКИ КАКЁИН','HIEROPHANT GREEN','Япония · школа Джотаро','japan',42,['#922d54','#315b55','#c68f76'],'Изумрудный всплеск перекрывает коридор!',{rings:.18}),
  makeEnemy('gray-fly','ГРЭЙ ФЛАЙ','TOWER OF GRAY','Рейс в Гонконг','sea',40,['#6f665b','#5a493d','#ad7d67'],'Никто не уйдёт с этого самолёта живым!',{interval:520,speed:132,rings:.03}),
  makeEnemy('tennille','КАПИТАН ТЕННИЛЬ','DARK BLUE MOON','Южно-Китайское море','sea',45,['#172c45','#315d79','#b78368'],'Под водой мой стенд не имеет равных!',{rings:.28}),
  makeEnemy('forever','ФОРЕВЕР','STRENGTH','Дрейфующий грузовой корабль','sea',46,['#4b2d20','#84623a','#8d6047'],'Весь корабль и есть мой стенд!',{interval:530}),
  makeEnemy('devo','ДЕВО ПРОКЛЯТЫЙ','EBONY DEVIL','Сингапур · отель','asia',48,['#2a182f','#803f54','#a56d5d'],'Чем сильнее ненависть, тем опаснее кукла!',{rings:.2}),
  makeEnemy('rubber-soul','РАББЕР СОУЛ','YELLOW TEMPERANCE','Сингапур · канатная дорога','asia',50,['#d1a326','#aa6d22','#bd876a'],'Мой стенд поглотит любую атаку!',{damage:4}),
  makeEnemy('j-geil','ДЖЕЙ ГЕЙЛ','HANGED MAN','Калькутта · переулки','asia',52,['#ded7c5','#6b4251','#a66b58'],'Я перемещаюсь между отражениями!',{speed:128,rings:.22}),
  makeEnemy('hol-horse','ХОЛ ХОРС','EMPEROR','Калькутта · площадь','asia',55,['#e8e1c2','#b77a2e','#d7a47f'],'Моя пуля сама выбирает траекторию!',{interval:500,speed:138,rings:.03,damage:3}),
  makeEnemy('nena','НЕНА','EMPRESS','Варанаси · больница','asia',49,['#681f31','#973c45','#c78470'],'Паразит уже стал частью твоего тела!',{rings:.25}),
  makeEnemy('zz','ЗИ-ЗИ','WHEEL OF FORTUNE','Дорога в Пакистан','asia',52,['#433221','#7b381f','#bd8163'],'Вы не уйдёте от моей машины!',{speed:145,rings:.02}),
  makeEnemy('enya','ЭНЬЯ','JUSTICE','Город-призрак','asia',58,['#d5d0c3','#4b495a','#a37768'],'Мой туман управляет каждой раной!',{rings:.36}),
  makeEnemy('steely-dan','СТИЛИ ДЭН','LOVERS','Карачи · рынок','asia',54,['#56354e','#31526a','#bd8167'],'Самый маленький стенд причиняет самую большую боль!',{interval:450}),
  makeEnemy('arabia-fats','АРАБИЯ ФЭТС','THE SUN','Аравийская пустыня','desert',50,['#33281e','#b16d2e','#a87358'],'Попробуйте пережить жар искусственного солнца!',{rings:.4,damage:5}),
  makeEnemy('mannish-boy','МЭННИШ БОЙ','DEATH THIRTEEN','Лагерь в пустыне · мир снов','desert',55,['#271b31','#51436c','#c18b76'],'В мире сна ваши стенды не помогут!',{rings:.32}),
  makeEnemy('cameo','КАМЕО','JUDGEMENT','Остров в Красном море','sea',57,['#856921','#4c3b61','#b48268'],'Я исполню три желания — против вас!',{damage:5}),
  makeEnemy('midler','МИДЛЕР','HIGH PRIESTESS','Дно Красного моря','sea',60,['#b24a66','#244d64','#c28872'],'Любой минерал станет моими зубами!',{speed:130,rings:.26}),
  makeEnemy('ndoul','Н’ДУЛ','GEB','Египетская пустыня','egypt',62,['#5c3926','#c96b35','#a96f51'],'GEB слышит каждый твой шаг!',{interval:610,speed:90,rings:.48}),
  makeEnemy('oingo','ОИНГО','KHNUM','Асуан · кафе','egypt',48,['#46383a','#7b5341','#b47d65'],'Я могу стать кем угодно!',{rings:.08}),
  makeEnemy('boingo','БОИНГО','TOHTH','Асуан · вокзал','egypt',48,['#382c46','#a56b32','#bd866d'],'Комикс уже предсказал твоё поражение!',{rings:.18}),
  makeEnemy('anubis','ЧАКА И АНУБИС','ANUBIS','Ком-Омбо · берег Нила','egypt',64,['#352c28','#6d5032','#a9765f'],'Меч запоминает каждое движение!',{interval:430,speed:145,rings:.08,damage:5}),
  makeEnemy('mariah','МАРАЯ','BASTET','Луксор · улицы','egypt',61,['#5f243b','#7f3d68','#c28a70'],'Магнитное поле становится всё сильнее!',{rings:.38}),
  makeEnemy('alessi','АЛЕССИ','SETHAN','Луксор · переулок','egypt',59,['#302336','#586143','#b17a62'],'Моя тень вернёт тебя в детство!',{speed:125,rings:.3}),
  makeEnemy('darby','ДАНИЭЛЬ ДЖЕЙ Д’АРБИ','OSIRIS','Каир · казино','cairo',68,['#4b254f','#46715a','#c59372'],'Поставишь душу на эту игру?',{interval:440,speed:118,rings:.12}),
  makeEnemy('pet-shop','ПЕТ ШОП','HORUS','Каир · ворота особняка','cairo',70,['#dfe7eb','#47718d','#af856f'],'Лёд перекрывает вход в особняк!',{interval:410,speed:145,rings:.34,damage:5}),
  makeEnemy('telence-darby','ТЕЛЕНС ТИ Д’АРБИ','ATUM','Особняк ДИО · игровой зал','cairo',72,['#374a6b','#6b3f76','#bd856d'],'Я прочитаю ответ прямо в твоей душе!',{interval:410,rings:.2}),
  makeEnemy('kenny-g','КЕННИ ДЖИ','TENORE SAX','Лабиринт особняка ДИО','cairo',52,['#282634','#4d4168','#a97562'],'Иллюзия не позволит найти настоящий коридор!',{rings:.4}),
  makeEnemy('vanilla-ice','ВАНИЛЛА АЙС','CREAM','Особняк ДИО · главный зал','cairo',82,['#cad4df','#542c73','#b88493'],'CREAM сотрёт тебя из этого мира!',{interval:390,speed:138,rings:.34,damage:5}),
  makeEnemy('nukesaku','НУКЕСАКУ','ВАМПИР','Особняк ДИО · лестница','cairo',38,['#48311f','#6c2430','#9f6755'],'Я самый хитрый слуга господина ДИО!',{interval:560,speed:92,rings:.02,damage:3}),
  {...makeEnemy('dio','ДИО','THE WORLD','Каир · мост на рассвете','cairo',100,['#f7c53b','#d7aa2e','#e4bc9a'],'Мир принадлежит мне!',{interval:340,speed:150,rings:.38,damage:6}),
    intro:['Каир. До рассвета осталось совсем немного.','ДИО преградил путь. Воздух стал тяжёлым — время остановилось.','ДИО: Ты правда решил подойти ближе, Джотаро?','ДЖОТАРО: Хватит болтать. Пора заканчивать.'],
    prompts:['ДИО неподвижен. Но его тень движется сама по себе.','Вокруг THE WORLD дрожит золотой воздух.','Часы перестали тикать.','ДИО тяжело дышит. Рассвет уже близко.'],
    rounds:['ДИО: ZA WARUDO! Время остановилось!','Мир вспыхивает золотом. Время снова движется.','Тишина лопается, как стекло. Ты всё ещё стоишь.'],
    defeat:['ДИО: Невозможно... Ты двигался в остановленном времени?','ДЖОТАРО: Ты проиграл по одной причине.','Ты разозлил меня.']}
];

const storyBeats = [
  'ДИО пробудил стенды семьи Джостаров. Холли тяжело больна; Джотаро должен отправиться в Египет за 50 дней.',
  'Какёин освобождён от контроля ДИО и присоединяется к Джотаро, Джозефу и Авдолу. Путь начинается в небе.',
  'После катастрофы самолёта крестоносцы идут морем, но даже капитан корабля оказался самозванцем.',
  'Пустой грузовой корабль превращается в огромный стенд. Команда должна найти его настоящего хозяина.',
  'В Сингапуре Польнарефф сталкивается с убийцей, который превращает ненависть в силу проклятой куклы.',
  'Враг принимает облик Какёина. Джотаро должен разоблачить подделку и спасти настоящего союзника.',
  'Польнарефф находит убийцу своей сестры — стенд, живущий в отражениях.',
  'Напарник Джей Гейла атакует управляемыми пулями. Крестоносцы получают шанс отомстить.',
  'На руке Джозефа растёт паразитический стенд. Победить его придётся хитростью.',
  'Обычная машина на горной дороге оказывается стендом, способным менять форму.',
  'Туман скрывает город мертвецов. Эния хочет отомстить за своего сына Джей Гейла.',
  'LOVERS проникает в мозг Джозефа, заставляя Джотаро терпеть унижения ради спасения деда.',
  'Посреди пустыни появляется второе солнце. Жара становится смертельной.',
  'Во сне никто не может вызвать стенд. Только Какёин помнит, что произошло прошлой ночью.',
  'Польнарефф просит вернуть погибших друзей, но глиняные копии исполняют желания против него.',
  'Подводный путь в Египет преграждает стенд, способный стать любым минералом.',
  'В Египте Иги присоединяется к группе. Незримый водяной стенд охотится по звуку.',
  'Братья Оинго и Боинго пытаются изменить судьбу с помощью перевоплощения и пророческого комикса.',
  'Предсказания TOHTH всегда сбываются, но их смысл может оказаться совсем не таким, как кажется.',
  'Древний меч овладевает каждым, кто берёт его в руки, и обучается после каждого удара.',
  'Прикосновение к розетке превращает героев в живые магниты на улицах Луксора.',
  'Тень ALESSI делает противника моложе. Польнареффу приходится сражаться, став ребёнком.',
  'В казино Д’Арби забирает души проигравших. Джотаро ставит всё на одну партию в покер.',
  'Иги находит особняк ДИО, но его ворота охраняет беспощадный ледяной сокол.',
  'Младший Д’Арби читает души игроков. Победа в видеоигре откроет путь дальше.',
  'TENORE SAX превращает коридоры особняка в бесконечный иллюзорный лабиринт.',
  'CREAM стирает материю из мира. Авдол и Игги жертвуют собой, защищая Польнареффа.',
  'Последний слуга пытается заманить героев в ловушку, но сам выдаёт расположение гроба ДИО.',
  'Финальная погоня проходит по ночному Каиру. До рассвета остаются минуты, а THE WORLD останавливает время.'
];

const sceneProfiles = [
  ['school','ШКОЛА ДЖОТАРО'],['plane','САЛОН САМОЛЁТА'],['sea','ПАЛУБА В ОКЕАНЕ'],['ship','КОРАБЛЬ-STRENGTH'],
  ['hotel','ОТЕЛЬ СИНГАПУРА'],['cable','КАНАТНАЯ ДОРОГА'],['alley','ЗЕРКАЛЬНЫЙ ПЕРЕУЛОК'],['square','ПЛОЩАДЬ КАЛЬКУТТЫ'],
  ['hospital','БОЛЬНИЦА ВАРАНАСИ'],['road','ГОРНАЯ ДОРОГА'],['ghost','ГОРОД МЁРТВЫХ'],['market','РЫНОК КАРАЧИ'],
  ['desert','ПУСТЫНЯ И ВТОРОЕ СОЛНЦЕ'],['dream','ПАРК СНОВ'],['island','ОСТРОВ ДЖИННА'],['seabed','ДНО КРАСНОГО МОРЯ'],
  ['egypt-desert','ПЕСКИ ЕГИПТА'],['cafe','КАФЕ ОИНГО'],['station','ВОКЗАЛ АСУАНА'],['river','БЕРЕГ НИЛА'],
  ['luxor','УЛИЦЫ ЛУКСОРА'],['alley','ПЕРЕУЛКИ ЛУКСОРА'],['casino','КАЗИНО Д’АРБИ'],['mansion-gate','ВОРОТА ОСОБНЯКА'],
  ['game-room','ИГРОВОЙ ЗАЛ'],['maze','ИЛЛЮЗОРНЫЙ ЛАБИРИНТ'],['mansion','ГЛАВНЫЙ ЗАЛ ДИО'],['stairs','ЛЕСТНИЦА К ГРОБУ'],
  ['bridge','МОСТ КАИРА']
].map(([type,label])=>({type,label}));

const characters = [
  {id:'jotaro',name:'ДЖОТАРО',full:'Джотаро Куджо',stand:'STAR PLATINUM',color:'#ff365b',coat:'#342451',hp:0,power:.10,speed:0,defense:0,skill:'Сильные и точные удары'},
  {id:'joseph',name:'ДЖОЗЕФ',full:'Джозеф Джостар',stand:'HERMIT PURPLE',color:'#b66cff',coat:'#5a315f',hp:18,power:0,speed:0,defense:0,skill:'Дополнительные 18 ОЗ'},
  {id:'avdol',name:'АВДОЛ',full:'Мохаммед Авдол',stand:'MAGICIAN’S RED',color:'#ff7a28',coat:'#8b342b',hp:6,power:.05,speed:0,defense:1,skill:'Защита от одного урона'},
  {id:'iggy',name:'ИГГИ',full:'Игги',stand:'THE FOOL',color:'#e8c690',coat:'#7b5d43',hp:-4,power:0,speed:.22,defense:0,skill:'Высокая скорость движения'},
  {id:'polnareff',name:'ПОЛЬНАРЕФФ',full:'Жан-Пьер Польнарефф',stand:'SILVER CHARIOT',color:'#b9e8ff',coat:'#476a82',hp:0,power:.18,speed:.06,defense:0,skill:'Максимальный урон в атаке'},
  {id:'kakyoin-hero',name:'КАКЁИН',full:'Нориаки Какёин',stand:'HIEROPHANT GREEN',color:'#44df9a',coat:'#315b55',hp:4,power:.06,speed:.10,defense:0,skill:'Баланс силы и скорости'}
];
const currentCharacter=()=>characters.find(character=>character.id===G.character)||characters[0];
const miniEnemyTypes=[
  {id:'zombie',name:'ЗОМБИ JUSTICE',color:'#76916c',hp:3},
  {id:'fleshbud',name:'ПЛОТСКАЯ ПОЧКА',color:'#d74b76',hp:2},
  {id:'lovers',name:'ПАРАЗИТ LOVERS',color:'#ac62dd',hp:2},
  {id:'vampire',name:'СЛУГА-ВАМПИР',color:'#633047',hp:4},
  {id:'clay',name:'ГЛИНЯНЫЙ ДВОЙНИК',color:'#a87653',hp:3},
  {id:'fog',name:'КУКЛА ТУМАНА',color:'#b9b5c6',hp:3}
];

const specialMoves = {
  'kakyoin':[['Изумрудная сеть','emerald','wall'],['Нити HIEROPHANT','emerald','chase']],
  'gray-fly':[['Башенная игла','fly','fan'],['Сверхзвуковой рой','fly','spiral']],
  'tennille':[['Панцирные резаки','bubble','pincer'],['Подводный водоворот','water','spiral']],
  'forever':[['Стальная клетка','debris','wall'],['Корабельные крюки','slash','cross']],
  'devo':[['Проклятая кукла','shadow','chase'],['Лезвия из-под кровати','knife','burst']],
  'rubber-soul':[['Поглощение материи','blob','pincer'],['Жёлтая копия','blob','radial']],
  'j-geil':[['Прыжок по отражениям','mirror','cross'],['Стеклянный разрез','mirror','fan']],
  'hol-horse':[['Изогнутая траектория','emperor','chase'],['Рикошет EMPEROR','emperor','burst']],
  'nena':[['Паразитический нарост','parasite','chase'],['Кровавый захват','parasite','trap']],
  'zz':[['Таран WHEEL OF FORTUNE','wheel','wall'],['Бензиновый залп','fire','rain']],
  'enya':[['Армия туманных мертвецов','fog','radial'],['Нити из ран','fog','chase']],
  'steely-dan':[['Вторжение LOVERS','lovers','fan'],['Отражение боли','lovers','pincer']],
  'arabia-fats':[['Солнечный луч','fire','cross'],['Тепловой мираж','fire','wave']],
  'mannish-boy':[['Коса мира снов','scythe','spiral'],['Колесо кошмаров','scythe','radial']],
  'cameo':[['Глиняные двойники','clay','pincer'],['Ловушка трёх желаний','clay','trap']],
  'midler':[['Минеральные клыки','tooth','wall'],['Сжатие морского дна','tooth','cross']],
  'ndoul':[['Водяной клинок','water','fan'],['Удар из-под песка','water','trap']],
  'oingo':[['Взрывной апельсин','bomb','rain'],['Ложный двойник','bomb','burst']],
  'boingo':[['Страница судьбы','pixel','wall'],['Предсказанная ловушка','pixel','trap']],
  'anubis':[['Запоминающий клинок','slash','fan'],['Одержимость ANUBIS','slash','spiral']],
  'mariah':[['Магнитное столкновение','magnet','pincer'],['Ливень металла','magnet','rain']],
  'alessi':[['Омолаживающая тень','shadow','wave'],['Детская ловушка','shadow','chase']],
  'darby':[['Ставка душой','card','trap'],['Покерный шквал','card','fan']],
  'pet-shop':[['Буря сосулек','ice','rain'],['Ледяная тюрьма','ice','wall']],
  'telence-darby':[['Чтение души','pixel','chase'],['GAME OVER','pixel','cross']],
  'kenny-g':[['Иллюзорный коридор','sound','wave'],['Звуковой лабиринт','sound','radial']],
  'vanilla-ice':[['Сфера пустоты','void','chase'],['Спиральное стирание','void','spiral']],
  'nukesaku':[['Прыжок вампира','bat','burst'],['Укус четырёх лиц','bat','pincer']],
  'dio':[['Остановка времени: ножи','dio-knife','fan'],['ROAD ROLLER!','debris','rain']]
};

const scripts = {
  item: ['Ты выпил холодный кофе из банки.', 'Вкус ужасный. Но отступать уже поздно. Восстановлено 14 ОЗ.'],
  final: ['РАССВЕТ ПОБЕЖДАЕТ ТЬМУ.']
};

const currentEnemy = () => enemies[G.enemyIndex];
const loadProgress = () => { try { return JSON.parse(localStorage.getItem('stardust-save')); } catch { return null; } };
const saveProgress = () => { try { localStorage.setItem('stardust-save',JSON.stringify({enemyIndex:G.enemyIndex,hp:G.hp,upgradePoints:G.upgradePoints,upgrades:G.upgrades,character:G.character})); } catch {} };
const clearProgress = () => { try { localStorage.removeItem('stardust-save'); } catch {} };

function titleScreen() {
  cancelAnimationFrame(G.raf);
  const saved=loadProgress();
  app.innerHTML = `
    <main class="title-screen">
      <div class="sun"></div><div class="city"></div>
      <section class="title-wrap">
        <div class="eyebrow">ФАНАТСКИЙ ИГРОВОЙ ПРОТОТИП</div>
        <h1>STAR<br>DUST <span>ПОСЛЕДНЯЯ ОСТАНОВКА</span></h1>
        <p class="tagline">Путь из Японии в Египет. Спаси Холли, найди ДИО и переживи атаки всех основных вражеских стендов.</p>
        <button class="start-btn" id="start">▶ ${saved?'Продолжить путь':'Начать путешествие'}</button>${saved?'<button class="new-game-btn" id="newGame">Новая игра</button>':''}<span class="help">29 БИТВ · 6 ГЛАВ · ОТКРЫТЫЕ ЛОКАЦИИ</span>
      </section>
      <div class="grain"></div>
    </main>`;
  document.querySelector('#start').addEventListener('click',()=>saved?startGame(false):showCharacterSelect());
  document.querySelector('#newGame')?.addEventListener('click',showCharacterSelect);
}

function showCharacterSelect(){
  cancelAnimationFrame(G.raf);
  app.innerHTML=`<main class="character-select"><div class="select-header"><small>КРЕСТОНОСЦЫ ЗВЁЗДНОЙ ПЫЛИ</small><h2>ВЫБЕРИ ГЕРОЯ</h2><p>Выбранного персонажа нельзя сменить до начала новой игры.</p></div><div class="character-grid">${characters.map(character=>`<button class="character-card char-${character.id}" data-character="${character.id}" style="--char-color:${character.color};--char-coat:${character.coat}"><div class="card-portrait"><i></i><b></b></div><strong>${character.full}</strong><span>${character.stand}</span><small>${character.skill}</small></button>`).join('')}</div><button class="select-back" id="selectBack">← Назад</button><div class="grain"></div></main>`;
  document.querySelectorAll('[data-character]').forEach(card=>card.addEventListener('click',()=>startGame(true,card.dataset.character)));
  document.querySelector('#selectBack').addEventListener('click',titleScreen);
}

function startGame(forceNew=false,characterId=null) {
  const saved=forceNew?null:loadProgress();
  if(forceNew)clearProgress();
  const savedIndex=Number.isInteger(saved?.enemyIndex)?Math.min(saved.enemyIndex,enemies.length-1):0;
  const upgrades={vitality:0,power:0,speed:0,defense:0,...(saved?.upgrades||{})};
  Object.keys(upgrades).forEach(key=>upgrades[key]=Math.max(0,Math.floor(Number(upgrades[key])||0)));
  const selectedId=characters.some(hero=>hero.id===(characterId||saved?.character))?(characterId||saved.character):'jotaro';
  const selectedHero=characters.find(hero=>hero.id===selectedId);
  G.maxHp=40+upgrades.vitality*6+selectedHero.hp;
  const savedHp=Number.isFinite(saved?.hp)?Math.max(1,Math.min(G.maxHp,saved.hp)):G.maxHp;
  Object.assign(G, { hp:savedHp, character:selectedId, enemyIndex:savedIndex, upgradePoints:Math.max(0,Math.floor(saved?.upgradePoints||0)), upgrades, round:0, phase:'explore', focused:0, item:true, standUsed:false, bullets:[], rings:[], attacked:false });
  G.enemyHp = currentEnemy().hp;
  if(G.upgradePoints>0){renderGame();showUpgradeScreen()}else startExploration();
}

function startExploration() {
  cancelAnimationFrame(G.raf); G.phase='explore'; G.touchKeys.clear(); G.moveTarget=null; G.areaZone=0;
  const enemy=currentEnemy(),scene=sceneProfiles[G.enemyIndex],hero=currentCharacter();
  const mobPositions=[[300,350],[780,700],[1150,700],[1380,300],[1500,740]];
  G.mobs=mobPositions.map(([x,y],index)=>{const type=miniEnemyTypes[(G.enemyIndex+index)%miniEnemyTypes.length];return{id:`mob-${index}`,x,y,hp:type.hp,maxHp:type.hp,type,cooldown:0}});
  app.innerHTML=`<main class="explore-screen chapter-${enemy.chapter} area-${enemy.id} scene-${scene.type}">
    <div class="world-shell" id="world">
      <div class="world-map" id="worldMap">
        <div class="world-road road-a"></div><div class="world-road road-b"></div><div class="world-road road-c"></div><div class="world-road road-d"></div>
        ${Array.from({length:9},(_,i)=>`<div class="building b${i+1}"></div>`).join('')}
        <div class="location-landmark"><i></i><b>${scene.label}</b></div>
        <div class="zone-sign sign-1">ЗОНА I</div><div class="zone-sign sign-2">ЗОНА II</div><div class="zone-sign sign-3">АРЕНА</div>
        <div class="enemy-marker" id="goal"><span>◆</span><div class="map-enemy-avatar" style="--avatar-hair:${enemy.hair};--avatar-body:${enemy.body}"><i></i></div><b id="goalName">ПЕРЕХОД</b></div>
        ${G.mobs.map(mob=>`<div class="mini-enemy mini-${mob.type.id}" id="${mob.id}" style="--mob-color:${mob.type.color};transform:translate(${mob.x}px,${mob.y}px)"><i></i><b>${mob.hp}</b><span>${mob.type.name}</span></div>`).join('')}
        <div class="player-sprite hero-${hero.id}" id="player" style="--hero-coat:${hero.coat};--hero-color:${hero.color}"><div class="player-head"></div><div class="player-coat"></div><span>${hero.name}</span></div>
      </div>
      <div class="world-top"><span>${enemy.place.toUpperCase()}</span><span id="worldStatus">${hero.name} · ОЗ ${G.hp}/${G.maxHp} · МИНИ-ВРАГИ ${G.mobs.length}</span></div>
      <div class="journey-progress"><i style="width:${G.enemyIndex/(enemies.length-1)*100}%"></i></div>
      <div class="quest">ЦЕЛЬ: <strong>${enemy.name}</strong> · ${enemy.stand}<small class="story-beat">${storyBeats[G.enemyIndex]}</small><small id="zoneLabel">ЗОНА 1 / 3 · Доберись до перехода</small></div>
      <div class="minimap"><i id="mapDot"></i><b id="mapGoal"></b></div>
      <div class="world-dpad" aria-label="Управление героем">
        <button class="world-key up" data-key="arrowup">▲</button>
        <button class="world-key left" data-key="arrowleft">◀</button>
        <button class="world-key down" data-key="arrowdown">▼</button>
        <button class="world-key right" data-key="arrowright">▶</button>
      </div><button class="world-attack" id="worldAttack"><b>✦</b> АТАКА<small>${hero.stand}</small></button>
    </div><div class="grain"></div>
  </main>`;
  const world=document.querySelector('#world');
  const routes=[
    [[520,700],[960,650],[1640,700]],
    [[390,300],[930,280],[1580,310]],
    [[380,690],[930,260],[1640,660]]
  ];
  G.zoneGoals=routes[G.enemyIndex%routes.length].map(([x,y])=>({x,y}));
  G.player={x:120,y:G.enemyIndex%2?300:700}; G.goal={...G.zoneGoals[0]}; G.camera={x:0,y:0};
  bindWorldControls(world); updateZoneUI(); G.lastTime=performance.now(); G.raf=requestAnimationFrame(exploreLoop);
}

function updateZoneUI(){
  const final=G.areaZone===G.zoneGoals.length-1;
  const label=document.querySelector('#zoneLabel'),name=document.querySelector('#goalName'),marker=document.querySelector('#goal');
  if(label)label.textContent=final?'ЗОНА 3 / 3 · Враг находится на арене':`ЗОНА ${G.areaZone+1} / 3 · Доберись до следующего района`;
  if(name)name.textContent=final?currentEnemy().name:'ПЕРЕХОД';
  marker?.classList.toggle('final',final);
}

function bindWorldControls(world) {
  world.querySelectorAll('.world-key').forEach(button=>{
    const key=button.dataset.key;
    const press=event=>{event.preventDefault();event.stopPropagation();G.moveTarget=null;G.touchKeys.add(key);button.classList.add('pressed');button.setPointerCapture?.(event.pointerId)};
    const lift=event=>{event.preventDefault();event.stopPropagation();G.touchKeys.delete(key);button.classList.remove('pressed')};
    button.addEventListener('pointerdown',press);button.addEventListener('pointerup',lift);button.addEventListener('pointercancel',lift);button.addEventListener('lostpointercapture',lift);
  });
  document.querySelector('#worldAttack')?.addEventListener('pointerdown',event=>{event.preventDefault();event.stopPropagation();playerWorldAttack()});
  world.addEventListener('pointerdown',event=>{
    if(event.target.closest('.world-dpad'))return;
    const rect=world.getBoundingClientRect(),scaleX=world.clientWidth/rect.width,scaleY=world.clientHeight/rect.height;
    G.moveTarget={x:G.camera.x+(event.clientX-rect.left)*scaleX,y:G.camera.y+(event.clientY-rect.top)*scaleY};
  });
}

function playerWorldAttack(){
  if(G.phase!=='explore'||!G.worldAttackReady)return;
  G.worldAttackReady=false;const hero=currentCharacter(),player=document.querySelector('#player');
  const radius=hero.id==='kakyoin-hero'?175:hero.id==='avdol'?150:115;
  const damage=['jotaro','polnareff'].includes(hero.id)?2:1;
  player?.classList.add('attacking');document.querySelector('#worldAttack')?.classList.add('active');
  G.mobs.forEach(mob=>{
    if(mob.hp>0&&Math.hypot(mob.x-G.player.x,mob.y-G.player.y)<radius){
      mob.hp-=damage;const element=document.querySelector(`#${mob.id}`);element?.classList.add('mob-hit');
      const hp=element?.querySelector('b');if(hp)hp.textContent=Math.max(0,mob.hp);
      setTimeout(()=>element?.classList.remove('mob-hit'),260);
      if(mob.hp<=0){element?.classList.add('defeated');G.hp=Math.min(G.maxHp,G.hp+2)}
    }
  });
  const alive=G.mobs.filter(mob=>mob.hp>0).length,status=document.querySelector('#worldStatus');
  if(status)status.textContent=`${hero.name} · ОЗ ${G.hp}/${G.maxHp} · МИНИ-ВРАГИ ${alive}`;
  setTimeout(()=>{G.worldAttackReady=true;player?.classList.remove('attacking');document.querySelector('#worldAttack')?.classList.remove('active')},520);
}

function exploreLoop(now) {
  if(G.phase!=='explore')return;
  const world=document.querySelector('#world'),map=document.querySelector('#worldMap'); if(!world||!map)return;
  const dt=Math.min(.04,(now-G.lastTime)/1000);G.lastTime=now;
  let dx=0,dy=0;
  if(G.keys.has('arrowleft')||G.keys.has('a')||G.touchKeys.has('arrowleft'))dx--;
  if(G.keys.has('arrowright')||G.keys.has('d')||G.touchKeys.has('arrowright'))dx++;
  if(G.keys.has('arrowup')||G.keys.has('w')||G.touchKeys.has('arrowup'))dy--;
  if(G.keys.has('arrowdown')||G.keys.has('s')||G.touchKeys.has('arrowdown'))dy++;
  if(!dx&&!dy&&G.moveTarget){const tx=G.moveTarget.x-G.player.x,ty=G.moveTarget.y-G.player.y,dist=Math.hypot(tx,ty);if(dist>8){dx=tx/dist;dy=ty/dist}else G.moveTarget=null}
  if(dx&&dy&&!G.moveTarget){dx*=.707;dy*=.707}
  const moving=dx||dy,speed=190*(1+G.upgrades.speed*.05+currentCharacter().speed);
  const obstacles=[[0,0,360,220],[650,0,350,180],[1350,0,450,230],[0,850,360,250],[720,850,350,250],[1450,820,350,280],[430,420,240,180],[1030,360,260,190],[1450,430,250,170]];
  const blocked=(x,y)=>obstacles.some(([ox,oy,ow,oh])=>x>ox-24&&x<ox+ow+24&&y>oy-54&&y<oy+oh+28);
  const nx=Math.max(24,Math.min(G.worldWidth-28,G.player.x+dx*speed*dt));
  const ny=Math.max(72,Math.min(G.worldHeight-35,G.player.y+dy*speed*dt));
  if(!blocked(nx,G.player.y))G.player.x=nx;else if(G.moveTarget)G.moveTarget=null;
  if(!blocked(G.player.x,ny))G.player.y=ny;else if(G.moveTarget)G.moveTarget=null;
  const player=document.querySelector('#player'),goal=document.querySelector('#goal');
  if(player){player.style.transform=`translate(${G.player.x}px,${G.player.y}px)`;player.classList.toggle('walking',!!moving);player.classList.toggle('facing-left',dx<0)}
  if(goal)goal.style.transform=`translate(${G.goal.x}px,${G.goal.y}px)`;
  G.mobs.forEach(mob=>{
    if(mob.hp<=0)return;const distance=Math.hypot(G.player.x-mob.x,G.player.y-mob.y);
    if(distance<260&&distance>30){mob.x+=(G.player.x-mob.x)/distance*34*dt;mob.y+=(G.player.y-mob.y)/distance*34*dt}
    const element=document.querySelector(`#${mob.id}`);if(element)element.style.transform=`translate(${mob.x}px,${mob.y}px)`;
    if(distance<34&&now>mob.cooldown){mob.cooldown=now+1200;G.hp=Math.max(1,G.hp-Math.max(1,2-G.upgrades.defense));element?.classList.add('attacking');setTimeout(()=>element?.classList.remove('attacking'),350);const status=document.querySelector('#worldStatus');if(status)status.textContent=`${currentCharacter().name} · ОЗ ${G.hp}/${G.maxHp} · МИНИ-ВРАГИ ${G.mobs.filter(item=>item.hp>0).length}`}
  });
  G.camera.x=Math.max(0,Math.min(G.worldWidth-world.clientWidth,G.player.x-world.clientWidth*.5));
  G.camera.y=Math.max(0,Math.min(G.worldHeight-world.clientHeight,G.player.y-world.clientHeight*.5));
  map.style.transform=`translate(${-G.camera.x}px,${-G.camera.y}px)`;
  const mapDot=document.querySelector('#mapDot'),mapGoal=document.querySelector('#mapGoal');
  if(mapDot){mapDot.style.left=`${G.player.x/G.worldWidth*100}%`;mapDot.style.top=`${G.player.y/G.worldHeight*100}%`}
  if(mapGoal){mapGoal.style.left=`${G.goal.x/G.worldWidth*100}%`;mapGoal.style.top=`${G.goal.y/G.worldHeight*100}%`}
  if(Math.hypot(G.player.x-G.goal.x,G.player.y-G.goal.y)<58){
    if(G.areaZone<G.zoneGoals.length-1){G.areaZone++;G.goal={...G.zoneGoals[G.areaZone]};G.moveTarget=null;updateZoneUI()}
    else return startEncounter();
  }
  G.raf=requestAnimationFrame(exploreLoop);
}

function startEncounter(){
  cancelAnimationFrame(G.raf);G.touchKeys.clear();G.round=0;G.standUsed=false;G.item=true;G.enemyHp=currentEnemy().hp;saveProgress();
  renderGame();queueDialogue(currentEnemy().intro,showActions);
}

function renderGame() {
  const enemy = currentEnemy(), hero=currentCharacter();
  app.innerHTML = `
    <main class="game" style="--red:${hero.color}">
      <div class="topbar"><span>БИТВА ${String(G.enemyIndex+1).padStart(2,'0')} / ${enemies.length} · ${enemy.place.toUpperCase()}</span><span>${enemy.name}</span></div>
      <section class="game-shell">
        <div class="enemy-stage">
          <div class="enemy-name">${enemy.name}</div>
          <div class="stand-presence stand-${enemy.id}" style="--stand-color:${enemy.body}"><div class="stand-head"></div><div class="stand-body"></div><div class="stand-arms"></div><span>${enemy.stand}</span></div>
          <div class="enemy enemy-${enemy.id}" id="enemy" style="--enemy-hair:${enemy.hair};--enemy-body:${enemy.body};--enemy-face:${enemy.face}"><div class="legs"></div><div class="arm arm-left"></div><div class="arm arm-right"></div><div class="body"></div><div class="face"></div><div class="hair"></div><div class="accessory"></div><div class="stand-emblem">${enemy.stand.slice(0,1)}</div></div>
          <div class="enemy-hp" id="enemyHp">${G.enemyHp} / ${enemy.hp}</div>
        </div>
        <div class="hud">
          <div><div class="player-label">${hero.name}</div><div class="lv">${hero.stand}</div></div>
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
  const line=String(G.dialogueQueue.shift()).replaceAll('ДЖОТАРО',currentCharacter().name).replaceAll('Джотаро',currentCharacter().full);
  box.innerHTML = `${line}<span class="continue">▼</span>`;
}

function advanceDialogue() { if (G.phase === 'dialogue') showNextLine(); }

function showActions() {
  G.phase='actions'; disableActions(false);
  document.querySelector('#dialogue').innerHTML = enemyPrompt();
  updateActionFocus();
}

function enemyPrompt() {
  const foe=currentEnemy(),prompts=foe.prompts;
  if(G.enemyHp<=foe.hp*.5)return `${foe.stand} раскрывает усиленную форму атаки! Вторая фаза началась.`;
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
    if(G.standUsed) return queueDialogue([`${currentCharacter().stand} уже изучил способности этого противника.`], beginDodge);
    G.standUsed=true; G.hp=Math.min(G.maxHp,G.hp+7); updateHUD(); return queueDialogue([`${currentCharacter().stand} анализирует движения: ${currentEnemy().name}.`,'Ты замечаешь ритм следующей атаки. Восстановлено 7 ОЗ.'], beginDodge);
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
  const damage=Math.round((45+accuracy*55)*(1+G.upgrades.power*.08+currentCharacter().power)); G.enemyHp=Math.max(0,G.enemyHp-damage);
  const enemy=document.querySelector('#enemy'); enemy?.classList.add('hit');
  setTimeout(()=>enemy?.classList.remove('hit'),400);
  const enemyHp=document.querySelector('#enemyHp'); if(enemyHp) enemyHp.textContent=`${G.enemyHp} / ${currentEnemy().hp}`;
  const panel=document.querySelector('#panel');
  panel.innerHTML=`<div class="dialogue">${currentCharacter().stand} наносит ${damage} урона!${accuracy>.82?' Критический удар!':''}</div>`;
  setTimeout(()=>{
    if(G.enemyHp<=0) victory();
    else queueDialogue([currentEnemy().hurt], beginDodge);
  },700);
}

function beginDodge(){
  G.phase='dodge'; disableActions(true); G.bullets=[];G.rings=[];G.soul={x:50,y:55};G.patternCounter=0;
  G.dodgeDuration=Math.max(4200,5600-G.round*350); G.dodgeStart=performance.now();G.lastSpawn=0;G.lastTime=G.dodgeStart;
  G.touchKeys.clear();
  document.querySelector('#panel').innerHTML=`<div class="battle-box" id="battle">
    <div class="soul" id="soul"></div>
    <div class="small-note dodge-hint">ДВИГАЙ ДУШУ ПАЛЬЦЕМ ИЛИ КНОПКАМИ</div><div class="attack-name" id="attackName">${currentEnemy().stand}</div>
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
  const interval=Math.max(230,foe.interval-G.round*35);
  if(now-G.lastSpawn<interval)return;
  G.lastSpawn=now; G.patternCounter++;
  const shot=(x,y,vx,vy,kind,extra={})=>G.bullets.push({x,y,vx,vy,kind,born:now,el:null,hit:false,radius:extra.radius??16,...extra});
  const aimed=(x,y,speed,kind,extra={})=>{const a=Math.atan2(G.soul.y-y,G.soul.x-x);shot(x,y,Math.cos(a)*speed,Math.sin(a)*speed,kind,extra)};
  const ring=(x,y,kind='time')=>G.rings.push({x:Math.max(0,Math.min(w-60,x)),y:Math.max(0,Math.min(h-60,y)),born:now,kind,el:null,hit:false});
  const c=G.patternCounter;
  switch(foe.id){
    case 'kakyoin': for(let i=-1;i<=1;i++)shot(w+20,h*.5,-125,i*52,'emerald',{radius:13}); break;
    case 'gray-fly': shot(-20,20+Math.random()*(h-40),175,0,'fly',{wave:85,waveRate:9,radius:12}); break;
    case 'tennille': for(let i=0;i<2;i++)shot(Math.random()*w,h+25,0,-75-Math.random()*35,'bubble',{wave:38,waveRate:5,radius:18}); break;
    case 'forever': for(let i=0;i<2;i++)shot(Math.random()*w,-25,(Math.random()-.5)*35,105,'debris',{gravity:42,radius:19}); break;
    case 'devo': aimed(c%2?w+20:-20,c%2?15:h-15,145,'knife',{turn:(c%2?-.35:.35),radius:14}); break;
    case 'rubber-soul': shot(-25,Math.random()*h,75,0,'blob',{homing:.85,radius:22}); break;
    case 'j-geil': shot(c%2?-20:w+20,G.soul.y,c%2?190:-190,0,'mirror',{radius:11}); ring(G.soul.x-26,G.soul.y-26,'mirror'); break;
    case 'hol-horse': aimed(c%2?-20:w+20,Math.random()*h,145,'emperor',{turn:c%2?.7:-.7,radius:13}); break;
    case 'nena': {const a=c*1.7;shot(G.soul.x+Math.cos(a)*100,G.soul.y+Math.sin(a)*75,-Math.cos(a)*70,-Math.sin(a)*70,'parasite',{homing:.45,radius:18});break}
    case 'zz': for(let i=0;i<2;i++)shot(-35,(i?0.32:.72)*h,155+i*20,0,'wheel',{radius:22}); break;
    case 'enya': ring(Math.random()*(w-60),Math.random()*(h-60),'fog'); shot(Math.random()*w,-20,0,58,'fog',{wave:28,waveRate:3,radius:23}); break;
    case 'steely-dan': for(let i=0;i<4;i++)aimed(w+10,25+i*(h-50)/3,115+i*7,'lovers',{radius:8}); break;
    case 'arabia-fats': for(let i=0;i<3;i++)shot(Math.random()*w,-20,(Math.random()-.5)*30,125,'fire',{gravity:28,radius:15}); break;
    case 'mannish-boy': {for(let i=0;i<3;i++){const a=c*.8+i*2.094;shot(w/2,h/2,Math.cos(a)*105,Math.sin(a)*105,'scythe',{turn:.5,radius:16})}break}
    case 'cameo': aimed(-20,h*.25,120,'clay',{radius:20});aimed(w+20,h*.75,120,'clay',{radius:20});break;
    case 'midler': shot(Math.random()*w,-25,0,135,'tooth',{radius:17});shot(Math.random()*w,h+25,0,-115,'tooth',{radius:17});break;
    case 'ndoul': ring(G.soul.x-26+Math.random()*50-25,G.soul.y-26,'water');aimed(Math.random()*w,h+20,95,'water',{homing:.25,radius:17});break;
    case 'oingo': shot(Math.random()*w,-25,(Math.random()-.5)*45,45,'bomb',{gravity:95,radius:20});break;
    case 'boingo': ring(G.soul.x-26+(c%2?45:-45),G.soul.y-26,'forecast');break;
    case 'anubis': for(let i=0;i<2;i++)shot(i?w+20:-20,i?0:h,i?-165:165,i?115:-115,'slash',{radius:18});break;
    case 'mariah': shot(-20,h*.35,125,0,'magnet',{homing:.38,radius:17});shot(w+20,h*.65,-125,0,'magnet',{homing:.38,radius:17});break;
    case 'alessi': shot(Math.random()*w,h+20,0,-85,'shadow',{homing:.55,radius:21});break;
    case 'darby': for(let i=0;i<2;i++)aimed(i?w+15:-15,30+Math.random()*(h-60),135,'card',{turn:i?-.2:.2,radius:14});break;
    case 'pet-shop': for(let i=0;i<3;i++)shot(Math.random()*w,-25,(Math.random()-.5)*35,150+i*10,'ice',{radius:15});break;
    case 'telence-darby': for(let i=0;i<3;i++)shot(-20,28+((c+i)%5)*(h-56)/4,115+i*15,0,'pixel',{radius:15});break;
    case 'kenny-g': ring(w/2-26,h/2-26,'sound');ring(G.soul.x-26,G.soul.y-26,'sound');break;
    case 'vanilla-ice': ring(Math.random()*(w-60),Math.random()*(h-60),'void');shot(c%2?-30:w+30,Math.random()*h,c%2?65:-65,0,'void',{homing:.5,radius:26});break;
    case 'nukesaku': shot(-20,Math.random()*h,105,0,'bat',{wave:95,waveRate:7,radius:17});break;
    case 'dio': for(let i=0;i<4;i++)aimed(w+20,20+i*(h-40)/3,150+i*8,'dio-knife',{radius:13});if(c%3===0)ring(G.soul.x-26,G.soul.y-26,'time');break;
    default: aimed(w+20,Math.random()*h,foe.speed,'stand');
  }
  if(c%4===0){
    const moveList=specialMoves[foe.id]||[],move=moveList[(Math.floor(c/4)+G.round)%2];
    if(move){
      const [moveName,kind,formation]=move,attackName=document.querySelector('#attackName');
      if(attackName){attackName.textContent=moveName;attackName.classList.remove('flash');void attackName.offsetWidth;attackName.classList.add('flash')}
      if(formation==='fan')for(let i=0;i<5;i++)aimed(w+25,15+i*(h-30)/4,125+i*6,kind,{radius:14});
      if(formation==='wall')for(let i=0;i<5;i++)shot(w+25,18+i*(h-36)/4,-120-(i%2)*25,0,kind,{radius:15});
      if(formation==='chase')for(let i=0;i<2;i++)shot(i?w+25:-25,25+Math.random()*(h-50),i?-90:90,0,kind,{homing:.8,radius:18});
      if(formation==='spiral')for(let i=0;i<6;i++){const a=i*Math.PI/3+c*.2;shot(w/2,h/2,Math.cos(a)*100,Math.sin(a)*100,kind,{turn:.48,radius:15})}
      if(formation==='pincer'){for(let i=0;i<3;i++){aimed(-20,30+i*(h-60)/2,125,kind,{radius:16});aimed(w+20,30+i*(h-60)/2,125,kind,{radius:16})}}
      if(formation==='cross'){aimed(w/2,-20,145,kind,{radius:14});aimed(w/2,h+20,145,kind,{radius:14});aimed(-20,h/2,145,kind,{radius:14});aimed(w+20,h/2,145,kind,{radius:14})}
      if(formation==='radial')for(let i=0;i<8;i++){const a=i*Math.PI/4;shot(w/2,h/2,Math.cos(a)*105,Math.sin(a)*105,kind,{radius:14})}
      if(formation==='rain')for(let i=0;i<5;i++)shot(20+Math.random()*(w-40),-25,(Math.random()-.5)*30,115+i*7,kind,{gravity:35,radius:16});
      if(formation==='burst'){[[0,0],[w,0],[0,h],[w,h]].forEach(([x,y])=>aimed(x,y,135,kind,{radius:15}))}
      if(formation==='trap'){ring(G.soul.x-26,G.soul.y-26,'danger');ring(G.soul.x-96,G.soul.y-26,'danger');ring(G.soul.x+44,G.soul.y-26,'danger')}
      if(formation==='wave')for(let i=0;i<4;i++)shot(-20,25+i*(h-50)/3,115,0,kind,{wave:80,waveRate:7+i,radius:15});
    }
  }
  if(G.enemyHp<=foe.hp*.5 && c%2===0){
    const rageMode=G.enemyIndex%5;
    if(rageMode===0){for(let i=0;i<4;i++){const a=c*.55+i*Math.PI/2;shot(w/2,h/2,Math.cos(a)*125,Math.sin(a)*125,'rage',{turn:.32,radius:14})}}
    if(rageMode===1){shot(-25,G.soul.y,205,0,'beam',{radius:12});shot(w+25,h-G.soul.y,-205,0,'beam',{radius:12})}
    if(rageMode===2){ring(G.soul.x-26,G.soul.y-26,'danger');aimed(Math.random()*w,-20,145,'vortex',{homing:.7,radius:18})}
    if(rageMode===3){for(let i=0;i<3;i++)shot(Math.random()*w,-25,(Math.random()-.5)*50,115,'meteor',{gravity:80,radius:18})}
    if(rageMode===4){aimed(-20,20,155,'shock',{wave:80,waveRate:10,radius:15});aimed(w+20,h-20,155,'shock',{wave:80,waveRate:10,radius:15})}
  }
}

function dodgeLoop(now){
  if(G.phase!=='dodge')return;
  const battle=document.querySelector('#battle'); if(!battle)return;
  const w=battle.clientWidth,h=battle.clientHeight,dt=Math.min(.035,(now-G.lastTime)/1000);G.lastTime=now;
  const speed=135*(1+G.upgrades.speed*.07+currentCharacter().speed); let dx=0,dy=0;
  if(G.keys.has('arrowleft')||G.keys.has('a')||G.touchKeys.has('arrowleft'))dx--; if(G.keys.has('arrowright')||G.keys.has('d')||G.touchKeys.has('arrowright'))dx++;
  if(G.keys.has('arrowup')||G.keys.has('w')||G.touchKeys.has('arrowup'))dy--; if(G.keys.has('arrowdown')||G.keys.has('s')||G.touchKeys.has('arrowdown'))dy++;
  if(dx&&dy){dx*=.707;dy*=.707} G.soul.x=Math.max(14,Math.min(w-18,G.soul.x+dx*speed*dt));G.soul.y=Math.max(14,Math.min(h-18,G.soul.y+dy*speed*dt));
  const soul=document.querySelector('#soul');if(soul){soul.style.left=`${G.soul.x}px`;soul.style.top=`${G.soul.y}px`}
  spawnPattern(now,w,h);
  G.bullets.forEach(b=>{
    const age=(now-b.born)/1000;
    if(b.homing){const s=Math.max(55,Math.hypot(b.vx,b.vy)),a=Math.atan2(G.soul.y-b.y,G.soul.x-b.x);b.vx+=(Math.cos(a)*s-b.vx)*b.homing*dt;b.vy+=(Math.sin(a)*s-b.vy)*b.homing*dt}
    if(b.turn){const a=b.turn*dt,cos=Math.cos(a),sin=Math.sin(a),vx=b.vx;b.vx=vx*cos-b.vy*sin;b.vy=vx*sin+b.vy*cos}
    if(b.gravity)b.vy+=b.gravity*dt;
    b.x+=b.vx*dt;b.y+=b.vy*dt+(b.wave?Math.sin(age*b.waveRate)*b.wave*dt:0);
    if(!b.el){b.el=document.createElement('div');b.el.className=`bullet bullet-${b.kind||'stand'}`;battle.appendChild(b.el)}
    b.el.style.transform=`translate(${b.x}px,${b.y}px) rotate(${Math.atan2(b.vy,b.vx)*180/Math.PI+90}deg)`;
    if(!b.hit&&Math.hypot(b.x-G.soul.x,b.y-G.soul.y)<b.radius){b.hit=true;takeDamage(currentEnemy().damage);b.el.classList.add('bullet-hit')}
  });
  G.bullets=G.bullets.filter(b=>{const keep=b.x>-60&&b.x<w+60&&b.y>-60&&b.y<h+60;if(!keep)b.el?.remove();return keep});
  G.rings.forEach(r=>{
    if(!r.el){r.el=document.createElement('div');r.el.className=`time-ring ring-${r.kind||'time'}`;battle.appendChild(r.el)}
    const age=now-r.born,scale=Math.max(.12,1-age/1600);r.el.style.left=r.x+'px';r.el.style.top=r.y+'px';r.el.style.transform=`scale(${scale})`;r.el.style.opacity=`${Math.min(1,scale*2)}`;
    if(!r.hit&&age>1250&&age<1600&&Math.hypot(r.x+26-G.soul.x,r.y+26-G.soul.y)<30){r.hit=true;takeDamage(currentEnemy().damage+1)}
  });
  G.rings=G.rings.filter(r=>{const keep=now-r.born<1650;if(!keep)r.el?.remove();return keep});
  if(G.hp<=0)return gameOver();
  if(now-G.dodgeStart>=G.dodgeDuration)return endDodge();
  G.raf=requestAnimationFrame(dodgeLoop);
}

function takeDamage(n){const damage=Math.max(1,n-G.upgrades.defense-currentCharacter().defense);G.hp=Math.max(0,G.hp-damage);updateHUD();const s=document.querySelector('#soul');if(s){s.animate([{opacity:0},{opacity:1},{opacity:0},{opacity:1}],{duration:380});}}
function endDodge(){
  cancelAnimationFrame(G.raf); G.round++;
  const lines=currentEnemy().rounds;
  queueDialogue([lines[Math.min(G.round-1,lines.length-1)]],showActions);
}
function victory(){
  cancelAnimationFrame(G.raf); disableActions(true);
  const isFinal=G.enemyIndex===enemies.length-1;
  queueDialogue(currentEnemy().defeat,()=>isFinal?showEnding():awardUpgradeAndAdvance());
}
function awardUpgradeAndAdvance(){
  G.enemyIndex++;G.upgradePoints++;G.round=0;G.enemyHp=currentEnemy().hp;G.standUsed=false;G.item=true;
  G.hp=Math.min(G.maxHp,G.hp+10);G.focused=0;saveProgress();showUpgradeScreen();
}
function showUpgradeScreen(){
  G.phase='upgrade';disableActions(true);document.querySelector('#actions')?.setAttribute('hidden','');
  const stats=G.upgrades;
  document.querySelector('#panel').innerHTML=`<div class="upgrade-screen"><div class="upgrade-title">✦ ОЧКО УЛУЧШЕНИЯ <b>${G.upgradePoints}</b></div><div class="upgrade-grid">
    <button data-upgrade="vitality"><strong>♥ ЖИВУЧЕСТЬ</strong><small>Макс. ОЗ ${G.maxHp} → ${G.maxHp+6}</small><i>Уровень ${stats.vitality}</i></button>
    <button data-upgrade="power"><strong>◆ СИЛА</strong><small>Урон +8%</small><i>Уровень ${stats.power}</i></button>
    <button data-upgrade="speed"><strong>➤ СКОРОСТЬ</strong><small>Движение +7%</small><i>Уровень ${stats.speed}</i></button>
    <button data-upgrade="defense"><strong>▣ ЗАЩИТА</strong><small>Получаемый урон −1</small><i>Уровень ${stats.defense}</i></button>
  </div></div>`;
  document.querySelectorAll('[data-upgrade]').forEach(button=>button.addEventListener('click',()=>applyUpgrade(button.dataset.upgrade)));
}
function applyUpgrade(stat){
  if(G.phase!=='upgrade'||G.upgradePoints<1||!(stat in G.upgrades))return;
  G.upgrades[stat]++;G.upgradePoints--;
  if(stat==='vitality'){G.maxHp+=6;G.hp=Math.min(G.maxHp,G.hp+6)}
  saveProgress();
  if(G.upgradePoints>0)showUpgradeScreen();else startExploration();
}
function showEnding(){
  G.phase='victory';clearProgress();
  document.querySelector('#panel').innerHTML=`<div class="dialogue" style="color:#f7c53b">РАССВЕТ ПОБЕЖДАЕТ ТЬМУ.<br><span class="small-note">Путь из Японии в Египет завершён. Повержено противников: ${enemies.length}.</span><br><button class="panel-btn" id="restart">СЫГРАТЬ СНОВА</button></div>`;
  document.querySelector('#restart')?.addEventListener('click',()=>startGame(true));
}
function retryCurrentEnemy(){G.hp=G.maxHp;saveProgress();startExploration();}
function gameOver(){
  G.phase='gameover';cancelAnimationFrame(G.raf);G.touchKeys.clear();
  document.querySelector('#panel').innerHTML='<div class="dialogue" style="color:#ff365b">ТВОЯ ДУША РАЗБИТА.<br><span class="small-note">Прогресс сохранён. Можно повторить текущую главу.</span><br><button class="panel-btn" id="retry">ПОВТОРИТЬ БОЙ</button></div>';
  document.querySelector('#retry')?.addEventListener('click',retryCurrentEnemy);disableActions(true);
}

window.addEventListener('keydown',e=>{
  const k=e.key.toLowerCase();G.keys.add(k);
  if(['arrowup','arrowdown','arrowleft','arrowright',' ','enter'].includes(k))e.preventDefault();
  if(G.phase==='explore'&&(k==='f'||k===' '))playerWorldAttack();
  else if(G.phase==='dialogue'&&(k==='enter'||k===' '))advanceDialogue();
  else if(G.phase==='attack'&&(k==='enter'||k===' '))resolveAttack();
  else if(G.phase==='gameover'&&(k==='enter'||k===' '))retryCurrentEnemy();
  else if(G.phase==='victory'&&(k==='enter'||k===' '))startGame(true);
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
