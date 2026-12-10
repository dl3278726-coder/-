package ai.arena.stardust;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.Rect;
import android.graphics.LinearGradient;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.view.MotionEvent;
import android.view.View;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.Random;

/** Native Java game view. No WebView or JavaScript is used. */
public final class GameView extends View {
    private static final float W = 1080f, H = 720f;
    private static final int TITLE=0, SELECT=1, WORLD=2, DIALOGUE=3, MENU=4,
            ATTACK=5, DODGE=6, UPGRADE=7, GAME_OVER=8, END=9;

    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Random random = new Random();
    private final SharedPreferences prefs;
    private final Bitmap heroesAtlas, enemiesAtlas, standsAtlas;
    private final List<Bullet> bullets = new ArrayList<>();
    private final List<MiniMob> mobs = new ArrayList<>();

    private int state=TITLE, enemyIndex=0, enemyHp=450, hp=40, maxHp=40;
    private int characterIndex=0, upgradePoints=0, vitality=0, power=0, speed=0, defense=0;
    private int zone=0, dialogueStep=0, patternCounter=0, heldX=0, heldY=0;
    private float playerX=110, playerY=600, goalX=520, goalY=590, cameraX=0, cameraY=0;
    private float soulX=470, soulY=520, stateTimer=0, spawnTimer=0, attackCursor=0, attackDirection=1;
    private float worldAttackTimer=0, invulnerable=0, touchTargetX=-1, touchTargetY=-1;
    private long lastFrame=System.nanoTime();
    private boolean draggingSoul=false, itemAvailable=true, standUsed=false;

    private static final String[] ENEMY_NAMES = {
        "НОРИАКИ КАКЁИН","ГРЭЙ ФЛАЙ","КАПИТАН ТЕННИЛЬ","ФОРЕВЕР","ДЕВО ПРОКЛЯТЫЙ",
        "РАББЕР СОУЛ","ДЖЕЙ ГЕЙЛ","ХОЛ ХОРС","НЕНА","ЗИ-ЗИ","ЭНЬЯ","СТИЛИ ДЭН",
        "АРАБИЯ ФЭТС","МЭННИШ БОЙ","КАМЕО","МИДЛЕР","Н’ДУЛ","ОИНГО","БОИНГО",
        "ЧАКА И АНУБИС","МАРАЯ","АЛЕССИ","ДАНИЭЛЬ Д’АРБИ","ПЕТ ШОП",
        "ТЕЛЕНС Д’АРБИ","КЕННИ ДЖИ","ВАНИЛЛА АЙС","НУКЕСАКУ","ДИО"
    };
    private static final String[] STANDS = {
        "HIEROPHANT GREEN","TOWER OF GRAY","DARK BLUE MOON","STRENGTH","EBONY DEVIL",
        "YELLOW TEMPERANCE","HANGED MAN","EMPEROR","EMPRESS","WHEEL OF FORTUNE","JUSTICE",
        "LOVERS","THE SUN","DEATH THIRTEEN","JUDGEMENT","HIGH PRIESTESS","GEB","KHNUM",
        "TOHTH","ANUBIS","BASTET","SETHAN","OSIRIS","HORUS","ATUM","TENORE SAX",
        "CREAM","VAMPIRE","THE WORLD"
    };
    private static final String[] PLACES = {
        "ШКОЛА ДЖОТАРО","САМОЛЁТ В ГОНКОНГ","ЮЖНО-КИТАЙСКОЕ МОРЕ","КОРАБЛЬ STRENGTH",
        "ОТЕЛЬ СИНГАПУРА","КАНАТНАЯ ДОРОГА","ПЕРЕУЛКИ КАЛЬКУТТЫ","ПЛОЩАДЬ КАЛЬКУТТЫ",
        "БОЛЬНИЦА ВАРАНАСИ","ГОРНАЯ ДОРОГА","ГОРОД-ПРИЗРАК","РЫНОК КАРАЧИ",
        "АРАВИЙСКАЯ ПУСТЫНЯ","МИР СНОВ","ОСТРОВ В КРАСНОМ МОРЕ","ДНО КРАСНОГО МОРЯ",
        "ЕГИПЕТСКАЯ ПУСТЫНЯ","КАФЕ АСУАНА","ВОКЗАЛ АСУАНА","БЕРЕГ НИЛА","УЛИЦЫ ЛУКСОРА",
        "ПЕРЕУЛОК ЛУКСОРА","КАЗИНО Д’АРБИ","ВОРОТА ОСОБНЯКА","ИГРОВОЙ ЗАЛ",
        "ИЛЛЮЗОРНЫЙ ЛАБИРИНТ","ОСОБНЯК ДИО","ЛЕСТНИЦА К ГРОБУ","МОСТ КАИРА"
    };
    private static final String[][] MOVES = {
        {"ИЗУМРУДНАЯ СЕТЬ","НИТИ HIEROPHANT"},{"БАШЕННАЯ ИГЛА","СВЕРХЗВУКОВОЙ РОЙ"},
        {"ПАНЦИРНЫЕ РЕЗАКИ","ПОДВОДНЫЙ ВОДОВОРОТ"},{"СТАЛЬНАЯ КЛЕТКА","КОРАБЕЛЬНЫЕ КРЮКИ"},
        {"ПРОКЛЯТАЯ КУКЛА","СКРЫТЫЕ ЛЕЗВИЯ"},{"ПОГЛОЩЕНИЕ МАТЕРИИ","ЖЁЛТАЯ КОПИЯ"},
        {"ПРЫЖОК ПО ОТРАЖЕНИЯМ","СТЕКЛЯННЫЙ РАЗРЕЗ"},{"ИЗОГНУТАЯ ПУЛЯ","РИКОШЕТ EMPEROR"},
        {"ПАРАЗИТИЧЕСКИЙ НАРОСТ","КРОВАВЫЙ ЗАХВАТ"},{"ТАРАН WHEEL OF FORTUNE","БЕНЗИНОВЫЙ ЗАЛП"},
        {"АРМИЯ МЕРТВЕЦОВ","НИТИ ИЗ РАН"},{"ВТОРЖЕНИЕ LOVERS","ОТРАЖЕНИЕ БОЛИ"},
        {"СОЛНЕЧНЫЙ ЛУЧ","ТЕПЛОВОЙ МИРАЖ"},{"КОСА МИРА СНОВ","КОЛЕСО КОШМАРОВ"},
        {"ГЛИНЯНЫЕ ДВОЙНИКИ","ТРИ ЖЕЛАНИЯ"},{"МИНЕРАЛЬНЫЕ КЛЫКИ","СЖАТИЕ ГЛУБИНЫ"},
        {"ВОДЯНОЙ КЛИНОК","УДАР ИЗ-ПОД ПЕСКА"},{"ВЗРЫВНОЙ АПЕЛЬСИН","ЛОЖНЫЙ ДВОЙНИК"},
        {"СТРАНИЦА СУДЬБЫ","ПРЕДСКАЗАННАЯ ЛОВУШКА"},{"ЗАПОМИНАЮЩИЙ КЛИНОК","ОДЕРЖИМОСТЬ ANUBIS"},
        {"МАГНИТНОЕ СТОЛКНОВЕНИЕ","ЛИВЕНЬ МЕТАЛЛА"},{"ОМОЛАЖИВАЮЩАЯ ТЕНЬ","ДЕТСКАЯ ЛОВУШКА"},
        {"СТАВКА ДУШОЙ","ПОКЕРНЫЙ ШКВАЛ"},{"БУРЯ СОСУЛЕК","ЛЕДЯНАЯ ТЮРЬМА"},
        {"ЧТЕНИЕ ДУШИ","GAME OVER"},{"ИЛЛЮЗОРНЫЙ КОРИДОР","ЗВУКОВОЙ ЛАБИРИНТ"},
        {"СФЕРА ПУСТОТЫ","СПИРАЛЬНОЕ СТИРАНИЕ"},{"ПРЫЖОК ВАМПИРА","УКУС ЧЕТЫРЁХ ЛИЦ"},
        {"ОСТАНОВКА ВРЕМЕНИ: НОЖИ","ROAD ROLLER!"}
    };

    private static final CharacterData[] CHARACTERS = {
        new CharacterData("ДЖОТАРО КУДЖО","STAR PLATINUM",Color.rgb(255,54,91),0,.10f,0,0),
        new CharacterData("ДЖОЗЕФ ДЖОСТАР","HERMIT PURPLE",Color.rgb(182,108,255),18,0,0,0),
        new CharacterData("МОХАММЕД АВДОЛ","MAGICIAN’S RED",Color.rgb(255,122,40),6,.05f,0,1),
        new CharacterData("ИГГИ","THE FOOL",Color.rgb(232,198,144),-4,0,.22f,0),
        new CharacterData("ПОЛЬНАРЕФФ","SILVER CHARIOT",Color.rgb(185,232,255),0,.18f,.06f,0),
        new CharacterData("КАКЁИН","HIEROPHANT GREEN",Color.rgb(68,223,154),4,.06f,.10f,0)
    };

    public GameView(Context context) {
        super(context);
        setFocusable(true);
        prefs=context.getSharedPreferences("stardust_java_save",Context.MODE_PRIVATE);
        heroesAtlas=BitmapFactory.decodeResource(getResources(),R.drawable.heroes_atlas);
        enemiesAtlas=BitmapFactory.decodeResource(getResources(),R.drawable.enemies_atlas);
        standsAtlas=BitmapFactory.decodeResource(getResources(),R.drawable.stands_atlas);
        p.setTypeface(android.graphics.Typeface.create("sans-serif",android.graphics.Typeface.BOLD));
        p.setFilterBitmap(false);
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float sx=getWidth()/W, sy=getHeight()/H;
        canvas.save(); canvas.scale(sx,sy);
        long now=System.nanoTime(); float dt=Math.min(.034f,(now-lastFrame)/1_000_000_000f); lastFrame=now;
        update(dt);
        if(state==TITLE) drawTitle(canvas);
        else if(state==SELECT) drawSelect(canvas);
        else if(state==WORLD) drawWorld(canvas);
        else drawBattle(canvas);
        canvas.restore();
        postInvalidateOnAnimation();
    }

    private void update(float dt) {
        stateTimer+=dt; if(invulnerable>0)invulnerable-=dt; if(worldAttackTimer>0)worldAttackTimer-=dt;
        if(state==WORLD) updateWorld(dt);
        if(state==DODGE) updateDodge(dt);
        if(state==ATTACK){attackCursor+=attackDirection*680*dt;if(attackCursor>690){attackCursor=690;attackDirection=-1;}if(attackCursor<0){attackCursor=0;attackDirection=1;}}
    }

    private void drawTitle(Canvas c) {
        gradient(c,0,0,W,H,0xff09050f,0xff25112f,true);
        for(int i=0;i<70;i++){float x=(i*157)%1080,y=(i*83)%720;float pulse=.35f+.65f*(float)Math.abs(Math.sin(stateTimer*1.5+i));p.setColor(Color.argb((int)(180*pulse),255,240,190));c.drawCircle(x,y,1+(i%3),p);}
        p.setShader(new RadialGradient(825,170,310,0x99d83f72,0x00331b48,Shader.TileMode.CLAMP));c.drawCircle(825,170,310,p);p.setShader(null);
        for(int i=0;i<9;i++){p.setColor(Color.argb(18+i*3,141,83,255));c.drawRect(700+i*32,0,715+i*32,360,p);}
        p.setShadowLayer(18,7,9,0xff542773);text(c,"STARDUST",70,190,92,Color.WHITE);p.clearShadowLayer();
        text(c,"ПОСЛЕДНЯЯ ОСТАНОВКА",82,252,27,Color.rgb(247,197,59));
        p.setColor(0x443f2450);c.drawRoundRect(rect(68,277,535,330),12,12,p);text(c,"НАТИВНАЯ JAVA-ВЕРСИЯ ДЛЯ ANDROID",80,310,16,Color.rgb(203,185,214));
        button(c,rect(80,430,410,500),prefs.contains("enemy" )?"ПРОДОЛЖИТЬ":"НАЧАТЬ ИГРУ",Color.rgb(247,197,59));
        if(prefs.contains("enemy")) button(c,rect(440,430,680,500),"НОВАЯ ИГРА",Color.rgb(85,63,96));
        text(c,"29 БОССОВ · МИНИ-ВРАГИ · УЛУЧШЕНИЯ",82,555,14,Color.rgb(173,151,185));
    }

    private void drawSelect(Canvas c) {
        fill(c,Color.rgb(13,8,19));text(c,"ВЫБЕРИ КРЕСТОНОСЦА",55,70,42,Color.WHITE);
        for(int i=0;i<CHARACTERS.length;i++){
            int col=i%3,row=i/3;float x=55+col*340,y=115+row*260;
            CharacterData ch=CHARACTERS[i];
            p.setStyle(Paint.Style.FILL);p.setColor(Color.rgb(24,16,31));c.drawRoundRect(rect(x,y,x+310,y+230),12,12,p);
            p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(4);p.setColor(ch.color);c.drawRoundRect(rect(x,y,x+310,y+230),12,12,p);p.setStyle(Paint.Style.FILL);
            drawHero(c,x+55,y+98,ch,i,1.5f);
            text(c,ch.name,x+115,y+55,18,Color.WHITE);text(c,ch.stand,x+115,y+85,12,ch.color);
            String bonus=i==0?"УРОН +10%":i==1?"+18 ОЗ":i==2?"ЗАЩИТА +1":i==3?"СКОРОСТЬ +22%":i==4?"УРОН +18%":"СИЛА И СКОРОСТЬ";
            text(c,bonus,x+115,y+130,12,Color.rgb(184,163,197));
        }
    }

    private void drawWorld(Canvas c) {
        int chapter=enemyIndex<2?0:enemyIndex<16?1:enemyIndex<22?2:3;
        int[] top={0xff25334f,0xff55303e,0xff8b5735,0xff35172f},bottom={0xff101622,0xff211522,0xff3b2b2d,0xff100a18};
        gradient(c,0,0,W,H,top[chapter],bottom[chapter],true);
        for(int i=0;i<36;i++){p.setColor(Color.argb(35+(i%4)*12,255,228,180));c.drawCircle((i*97)%1080,(i*53+(int)(stateTimer*8))%720,1+i%3,p);}c.save();c.translate(-cameraX,-cameraY);
        p.setColor(0x55000000);c.drawRect(0,532,1800,694,p);c.drawRect(512,0,664,1100,p);c.drawRect(1262,0,1404,1100,p);
        gradient(c,0,520,1800,680,0xffd0a26c,0xff8f684e,false);gradient(c,500,0,650,1100,0xffc79762,0xff795747,true);gradient(c,1250,0,1390,1100,0xffc79762,0xff795747,true);
        p.setColor(0x44fff0c0);for(int i=0;i<18;i++){c.drawRect(i*100,596,i*100+52,603,p);c.drawRect(570,i*70,578,i*70+35,p);c.drawRect(1317,i*70,1325,i*70+35,p);}
        drawLocationLandmark(c);
        int[][] buildings={{0,0,360,220},{650,0,1000,180},{1350,0,1800,230},{0,850,360,1100},{720,850,1070,1100},{1450,820,1800,1100},{430,350,670,500},{980,320,1200,470},{1450,380,1710,530}};
        for(int[] b:buildings){p.setColor(0x66000000);c.drawRect(b[0]+12,b[1]+12,b[2]+12,b[3]+12,p);gradient(c,b[0],b[1],b[2],b[3],0xff33263c,0xff140e1a,true);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(5);p.setColor(0xff765978);c.drawRect(b[0],b[1],b[2],b[3],p);p.setStyle(Paint.Style.FILL);for(int wx=b[0]+25;wx<b[2]-20;wx+=48)for(int wy=b[1]+28;wy<b[3]-18;wy+=46){p.setColor(((wx+wy)/40+enemyIndex)%3==0?0xaaf7c53b:0x333f3150);c.drawRect(wx,wy,wx+20,wy+17,p);}}
        for(MiniMob mob:mobs) if(mob.hp>0) drawMini(c,mob);
        drawGoal(c);drawHero(c,playerX,playerY,CHARACTERS[characterIndex],characterIndex,1f);
        c.restore();
        p.setColor(Color.argb(220,8,5,12));c.drawRect(18,15,1062,52,p);
        text(c,PLACES[enemyIndex],30,42,15,Color.WHITE);textRight(c,CHARACTERS[characterIndex].name+" · ОЗ "+hp+"/"+maxHp,1045,42,14,CHARACTERS[characterIndex].color);
        p.setColor(Color.argb(220,8,5,12));c.drawRect(18,65,520,148,p);
        text(c,"ЦЕЛЬ: "+ENEMY_NAMES[enemyIndex],32,91,16,Color.rgb(247,197,59));
        text(c,"ЗОНА "+(zone+1)+" / 3 · "+(zone==2?"НАЙДИ ВРАГА":"ДОБЕРИСЬ ДО ПЕРЕХОДА"),32,122,12,Color.rgb(188,170,198));
        drawWorldControls(c);
        if(worldAttackTimer>0){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(9);p.setColor(CHARACTERS[characterIndex].color);c.drawCircle(540,360,worldAttackTimer*240,p);p.setStyle(Paint.Style.FILL);}
    }

    private void drawLocationLandmark(Canvas c){
        int mode=enemyIndex%10;p.setColor(mode==2?Color.rgb(40,105,130):Color.rgb(45,27,54));
        if(mode==1){Path plane=new Path();plane.moveTo(850,245);plane.lineTo(1550,280);plane.lineTo(950,330);plane.close();c.drawPath(plane,p);}
        else if(mode==2){p.setColor(Color.rgb(31,91,112));c.drawRect(0,250,1800,510,p);}
        else if(mode==3){Path ship=new Path();ship.moveTo(830,300);ship.lineTo(1500,300);ship.lineTo(1350,450);ship.lineTo(900,450);ship.close();c.drawPath(ship,p);}
        else if(mode==8){p.setColor(Color.rgb(247,197,59));c.drawCircle(1050,210,95,p);}
        else {c.drawRect(820,160,1160,310,p);p.setColor(Color.rgb(247,197,59));for(int i=0;i<5;i++)c.drawRect(850+i*58,190,875+i*58,230,p);}
        text(c,PLACES[enemyIndex],820,480,17,Color.rgb(247,197,59));
    }

    private void drawWorldControls(Canvas c){
        button(c,rect(90,540,160,610),"▲",Color.rgb(42,26,54));button(c,rect(20,610,90,680),"◀",Color.rgb(42,26,54));
        button(c,rect(90,610,160,680),"▼",Color.rgb(42,26,54));button(c,rect(160,610,230,680),"▶",Color.rgb(42,26,54));
        button(c,rect(890,575,1050,680),"✦ АТАКА",worldAttackTimer>0?Color.rgb(247,197,59):Color.rgb(42,26,54));
    }

    private void updateWorld(float dt){
        float heroSpeed=205*(1+speed*.05f+CHARACTERS[characterIndex].speedBonus);float dx=heldX,dy=heldY;
        if(dx==0&&dy==0&&touchTargetX>=0){float vx=touchTargetX-playerX,vy=touchTargetY-playerY,d=(float)Math.hypot(vx,vy);if(d>8){dx=vx/d;dy=vy/d;}else{touchTargetX=-1;touchTargetY=-1;}}
        if(dx!=0&&dy!=0){dx*=.707f;dy*=.707f;}playerX=clamp(playerX+dx*heroSpeed*dt,25,1775);playerY=clamp(playerY+dy*heroSpeed*dt,70,1065);
        for(MiniMob mob:mobs){if(mob.hp<=0)continue;float vx=playerX-mob.x,vy=playerY-mob.y,d=(float)Math.hypot(vx,vy);if(d<250&&d>30){mob.x+=vx/d*34*dt;mob.y+=vy/d*34*dt;}if(d<32&&invulnerable<=0){hp=Math.max(1,hp-Math.max(1,2-defense-CHARACTERS[characterIndex].defense));invulnerable=1;}}
        cameraX=clamp(playerX-W/2,0,720);cameraY=clamp(playerY-H/2,0,380);
        if(Math.hypot(playerX-goalX,playerY-goalY)<55){zone++;if(zone>=3)startEncounter();else setGoal();}
    }

    private void setGoal(){int route=enemyIndex%3;if(route==0){goalX=zone==0?520:zone==1?980:1640;goalY=zone==1?620:690;}else if(route==1){goalX=zone==0?390:zone==1?930:1580;goalY=zone==2?310:290;}else{goalX=zone==0?390:zone==1?930:1640;goalY=zone==1?280:680;}}

    private void spawnMobs(){mobs.clear();float[][] pos={{300,340},{780,730},{1120,700},{1390,290},{1510,720}};for(int i=0;i<pos.length;i++)mobs.add(new MiniMob(pos[i][0],pos[i][1],2+(enemyIndex+i)%3,(enemyIndex+i)%6));}

    private void worldAttack(){if(worldAttackTimer>0)return;worldAttackTimer=.5f;float radius=characterIndex==5?175:characterIndex==2?150:120;int damage=(characterIndex==0||characterIndex==4)?2:1;for(MiniMob mob:mobs)if(mob.hp>0&&Math.hypot(mob.x-playerX,mob.y-playerY)<radius){mob.hp-=damage;if(mob.hp<=0)hp=Math.min(maxHp,hp+2);}}

    private void drawGoal(Canvas c){p.setColor(zone==2?Color.rgb(255,54,91):Color.rgb(247,197,59));c.drawCircle(goalX,goalY,30,p);textCentered(c,zone==2?ENEMY_NAMES[enemyIndex]:"ПЕРЕХОД",goalX,goalY+58,11,Color.WHITE);if(zone==2)drawEnemyModel(c,goalX,goalY-20,.45f);}

    private void drawMini(Canvas c,MiniMob m){int[] cs={0xff76916c,0xffd74b76,0xffac62dd,0xff633047,0xffa87653,0xffb9b5c6};p.setColor(0x55000000);c.drawOval(rect(m.x-22,m.y+23,m.x+22,m.y+36),p);p.setColor(cs[m.type]);p.setShadowLayer(9,0,0,cs[m.type]);c.drawCircle(m.x,m.y-20,15,p);c.drawRoundRect(rect(m.x-18,m.y-7,m.x+18,m.y+30),8,8,p);p.clearShadowLayer();p.setColor(0xff241827);c.drawCircle(m.x-6,m.y-22,2.5f,p);c.drawCircle(m.x+6,m.y-22,2.5f,p);p.setColor(0xfff7c53b);c.drawCircle(m.x+17,m.y-34,10,p);textCentered(c,""+m.hp,m.x+17,m.y-30,9,0xff100a16);}

    private void startEncounter(){zone=0;touchTargetX=-1;enemyHp=450;itemAvailable=true;standUsed=false;dialogueStep=0;state=DIALOGUE;save();}

    private void drawBattle(Canvas c){
        gradient(c,0,0,W,H,0xff25112f,0xff07050b,true);for(int i=0;i<14;i++){float y=(i*67+(stateTimer*18)%67);p.setColor(0x183f2750);c.drawRect(0,y,1080,y+2,p);}drawStandAndEnemy(c);
        text(c,CHARACTERS[characterIndex].name,35,350,18,CHARACTERS[characterIndex].color);text(c,"ОЗ "+hp+" / "+maxHp,35,380,13,Color.WHITE);
        p.setColor(Color.rgb(45,27,49));c.drawRect(205,360,520,378,p);p.setColor(0xffff365b);c.drawRect(205,360,205+315f*hp/maxHp,378,p);
        textRight(c,ENEMY_NAMES[enemyIndex]+" · "+enemyHp+"/450",1040,365,14,Color.rgb(190,170,200));
        if(state==DIALOGUE)drawDialogue(c);else if(state==MENU)drawMenu(c);else if(state==ATTACK)drawAttack(c);else if(state==DODGE)drawDodge(c);else if(state==UPGRADE)drawUpgrade(c);else if(state==GAME_OVER)drawGameOver(c);else if(state==END)drawEnd(c);
    }

    private void drawStandAndEnemy(Canvas c){
        int color=Color.HSVToColor(new float[]{(enemyIndex*43)%360,.62f,1f});float breathe=1+(float)Math.sin(stateTimer*2.2)*.035f;
        p.setShader(new RadialGradient(540,175,210,Color.argb(150,Color.red(color),Color.green(color),Color.blue(color)),Color.TRANSPARENT,Shader.TileMode.CLAMP));c.drawCircle(540,175,210,p);p.setShader(null);
        p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(5);p.setColor(Color.argb(80,color>>16&255,color>>8&255,color&255));c.drawCircle(540,170,125+(stateTimer*16)%45,p);c.drawCircle(540,170,180-(stateTimer*13)%45,p);p.setStyle(Paint.Style.FILL);
        if(standsAtlas!=null){int col=enemyIndex%8,row=enemyIndex/8;Rect src=new Rect(col*128,row*192,col*128+128,row*192+192);p.setAlpha(145);c.drawBitmap(standsAtlas,src,rect(390,15,690,355),p);p.setAlpha(255);}else{c.save();c.translate(540,190);c.scale(breathe,breathe);p.setColor(Color.argb(92,Color.red(color),Color.green(color),Color.blue(color)));c.drawCircle(0,-70,62,p);c.drawRoundRect(rect(-96,-35,96,165),40,40,p);c.drawRect(-155,0,-85,125,p);c.drawRect(85,0,155,125,p);c.restore();}
        p.setColor(0x88000000);c.drawOval(rect(400,345,680,385),p);textCentered(c,STANDS[enemyIndex],540,42,14,color);drawEnemyModel(c,540,245,1f);
    }

    private void drawEnemyModel(Canvas c,float x,float y,float scale){
        if(enemiesAtlas!=null){int col=enemyIndex%8,row=enemyIndex/8;Rect src=new Rect(col*128,row*192,col*128+128,row*192+192);float bob=(float)Math.sin(stateTimer*2.4+enemyIndex)*4*scale;p.setColor(0x66000000);c.drawOval(rect(x-82*scale,y+112*scale,x+82*scale,y+140*scale),p);c.drawBitmap(enemiesAtlas,src,rect(x-96*scale,y-165*scale+bob,x+96*scale,y+123*scale+bob),p);return;}
        c.save();c.translate(x,y);c.scale(scale,scale);int body=Color.HSVToColor(new float[]{(enemyIndex*47)%360,.58f,.82f}),hair=Color.HSVToColor(new float[]{(enemyIndex*37+40)%360,.66f,.95f});
        p.setColor(0x66000000);c.drawOval(rect(-78,130,78,160),p);
        p.setColor(body);c.drawRoundRect(rect(-70,-75,70,90),24,24,p);p.setColor(darken(body));c.drawRect(-70,55,70,90,p);
        p.setColor(body);c.drawRoundRect(rect(-62,70,-15,145),10,10,p);c.drawRoundRect(rect(15,70,62,145),10,10,p);c.drawRoundRect(rect(-100,-55,-65,75),14,14,p);c.drawRoundRect(rect(65,-55,100,75),14,14,p);
        p.setColor(0xffc58d73);c.drawCircle(0,-105,45,p);p.setColor(0xff241827);c.drawOval(rect(-27,-112,-8,-101),p);c.drawOval(rect(8,-112,27,-101),p);p.setColor(0xfff3d2bc);c.drawCircle(-17,-108,3,p);c.drawCircle(17,-108,3,p);
        p.setColor(hair);Path h=new Path();h.moveTo(-50,-118);h.lineTo(-42,-162);h.lineTo(-18,-143);h.lineTo(0,-170);h.lineTo(20,-143);h.lineTo(45,-164);h.lineTo(52,-118);h.close();c.drawPath(h,p);
        p.setColor(0xfff7c53b);c.drawCircle(0,0,20,p);textCentered(c,STANDS[enemyIndex].substring(0,1),0,6,13,0xff17101e);c.restore();
    }

    private void drawDialogue(Canvas c){p.setColor(Color.rgb(5,3,8));c.drawRect(45,400,1035,650,p);strokeRect(c,rect(45,400,1035,650),Color.WHITE,5);String line=dialogueStep==0?PLACES[enemyIndex]+". На пути появляется "+ENEMY_NAMES[enemyIndex]+".":dialogueStep==1?"СТЕНД: "+STANDS[enemyIndex]+". Приготовься к бою!":"Твой герой вызывает "+CHARACTERS[characterIndex].stand+".";textWrap(c,line,80,455,880,23,Color.WHITE);text(c,"КОСНИСЬ, ЧТОБЫ ПРОДОЛЖИТЬ ▼",700,620,11,Color.rgb(247,197,59));}

    private void drawMenu(Canvas c){p.setColor(Color.rgb(5,3,8));c.drawRect(45,405,1035,545,p);strokeRect(c,rect(45,405,1035,545),Color.WHITE,5);text(c,enemyHp<225?STANDS[enemyIndex]+" ПЕРЕХОДИТ ВО ВТОРУЮ ФАЗУ!":"Выбери действие.",75,458,18,Color.WHITE);String[] a={"БИТВА","СТЕНД","ПРЕДМЕТ","ПОЩАДА"};for(int i=0;i<4;i++)button(c,rect(45+i*250,570,235+i*250,650),a[i],Color.rgb(42,26,54));}

    private void drawAttack(Canvas c){p.setColor(Color.rgb(5,3,8));c.drawRect(155,430,925,620,p);strokeRect(c,rect(155,430,925,620),Color.WHITE,5);p.setColor(Color.WHITE);c.drawRect(190,520,890,528,p);p.setColor(Color.rgb(247,197,59));c.drawRect(535,490,545,558,p);p.setColor(CHARACTERS[characterIndex].color);c.drawRect(190+attackCursor,480,198+attackCursor,566,p);text(c,"КОСНИСЬ В НУЖНЫЙ МОМЕНТ",330,595,13,Color.WHITE);}

    private void beginDodge(){state=DODGE;stateTimer=0;spawnTimer=0;patternCounter=0;bullets.clear();soulX=500;soulY=520;}

    private void drawDodge(Canvas c){p.setColor(Color.rgb(3,2,5));c.drawRect(150,405,830,660,p);strokeRect(c,rect(150,405,830,660),Color.WHITE,5);textCentered(c,MOVES[enemyIndex][(patternCounter/4)%2],490,430,12,Color.rgb(247,197,59));p.setColor(CHARACTERS[characterIndex].color);Path heart=new Path();heart.moveTo(soulX,soulY+18);heart.cubicTo(soulX-30,soulY-3,soulX-18,soulY-25,soulX,soulY-10);heart.cubicTo(soulX+18,soulY-25,soulX+30,soulY-3,soulX,soulY+18);c.drawPath(heart,p);for(Bullet b:bullets){p.setColor(Color.argb(55,Color.red(b.color),Color.green(b.color),Color.blue(b.color)));c.drawCircle(b.x-b.vx*.08f,b.y-b.vy*.08f,b.radius*1.6f,p);p.setShadowLayer(12,0,0,b.color);p.setColor(b.color);if(b.shape%3==0)c.drawCircle(b.x,b.y,b.radius,p);else if(b.shape%3==1)c.drawRoundRect(rect(b.x-b.radius/2,b.y-b.radius,b.x+b.radius/2,b.y+b.radius),4,4,p);else{Path d=new Path();d.moveTo(b.x,b.y-b.radius);d.lineTo(b.x+b.radius,b.y);d.lineTo(b.x,b.y+b.radius);d.lineTo(b.x-b.radius,b.y);d.close();c.drawPath(d,p);}p.clearShadowLayer();}button(c,rect(875,445,940,510),"▲",0xff2a1a36);button(c,rect(810,510,875,575),"◀",0xff2a1a36);button(c,rect(875,510,940,575),"▼",0xff2a1a36);button(c,rect(940,510,1005,575),"▶",0xff2a1a36);text(c,"ВЕДИ ДУШУ ПАЛЬЦЕМ",820,625,10,Color.WHITE);}

    private void updateDodge(float dt){
        float s=145*(1+speed*.07f+CHARACTERS[characterIndex].speedBonus);soulX=clamp(soulX+heldX*s*dt,170,810);soulY=clamp(soulY+heldY*s*dt,445,640);spawnTimer-=dt;
        if(spawnTimer<=0){spawnTimer=Math.max(.20f,.52f-enemyIndex*.008f);spawnPattern();}
        Iterator<Bullet> it=bullets.iterator();while(it.hasNext()){Bullet b=it.next();if(b.homing){float a=(float)Math.atan2(soulY-b.y,soulX-b.x);b.vx+=(Math.cos(a)*b.speed-b.vx)*dt*.8f;b.vy+=(Math.sin(a)*b.speed-b.vy)*dt*.8f;}b.x+=b.vx*dt;b.y+=b.vy*dt;if(b.wave)b.y+=Math.sin(stateTimer*9)*70*dt;if(Math.hypot(b.x-soulX,b.y-soulY)<b.radius+11&&invulnerable<=0){takeDamage(3+enemyIndex/10);invulnerable=.55f;}if(b.x<110||b.x>870||b.y<365||b.y>700)it.remove();}
        if(hp<=0){state=GAME_OVER;bullets.clear();}else if(stateTimer>5.2f){state=MENU;bullets.clear();}
    }

    private void spawnPattern(){patternCounter++;int mode=enemyIndex%10,count=1+(patternCounter%4==0?3:0);for(int i=0;i<count;i++){Bullet b=new Bullet();b.color=Color.HSVToColor(new float[]{(enemyIndex*43+i*35)%360,.72f,1});b.radius=8+enemyIndex%7;b.shape=enemyIndex%3;b.speed=105+enemyIndex*2;float lane=430+random.nextFloat()*210;if(mode==0||mode==7){b.x=840;b.y=lane;aim(b,soulX,soulY);b.homing=mode==7;}else if(mode==1){b.x=140;b.y=lane;b.vx=b.speed;b.wave=true;}else if(mode==2){b.x=180+random.nextFloat()*620;b.y=390;b.vy=b.speed;}else if(mode==3){float a=(float)(patternCounter*.7+i*Math.PI*2/count);b.x=490;b.y=530;b.vx=(float)Math.cos(a)*b.speed;b.vy=(float)Math.sin(a)*b.speed;}else if(mode==4){b.x=i%2==0?140:840;b.y=lane;aim(b,soulX,soulY);}else if(mode==5){b.x=180+random.nextFloat()*620;b.y=650;b.vy=-b.speed;b.wave=true;}else if(mode==6){b.x=840;b.y=430+i*55;b.vx=-b.speed;}else if(mode==8){b.x=180+random.nextFloat()*620;b.y=390;b.vy=b.speed;b.homing=true;}else{b.x=i%2==0?140:840;b.y=i%2==0?420:640;aim(b,soulX,soulY);b.wave=true;}bullets.add(b);}}
    private void aim(Bullet b,float x,float y){float a=(float)Math.atan2(y-b.y,x-b.x);b.vx=(float)Math.cos(a)*b.speed;b.vy=(float)Math.sin(a)*b.speed;}

    private void takeDamage(int amount){hp=Math.max(0,hp-Math.max(1,amount-defense-CHARACTERS[characterIndex].defense));}

    private void drawUpgrade(Canvas c){p.setColor(Color.rgb(5,3,8));c.drawRect(90,390,990,675,p);strokeRect(c,rect(90,390,990,675),Color.rgb(247,197,59),5);text(c,"ОЧКО УЛУЧШЕНИЯ: "+upgradePoints,120,430,20,Color.rgb(247,197,59));String[] n={"ЖИВУЧЕСТЬ","СИЛА","СКОРОСТЬ","ЗАЩИТА"};int[] lv={vitality,power,speed,defense};for(int i=0;i<4;i++){float x=115+i*220;button(c,rect(x,470,x+190,620),n[i]+"\nУР. "+lv[i],Color.rgb(42,26,54));}}
    private void drawGameOver(Canvas c){fill(c,Color.rgb(10,3,8));textCentered(c,"ТВОЯ ДУША РАЗБИТА",540,290,45,Color.rgb(255,54,91));button(c,rect(390,400,690,490),"ПОВТОРИТЬ",Color.rgb(247,197,59));}
    private void drawEnd(Canvas c){fill(c,Color.rgb(18,10,24));textCentered(c,"РАССВЕТ ПОБЕЖДАЕТ ТЬМУ",540,260,40,Color.rgb(247,197,59));textCentered(c,"ПУТЬ ИЗ ЯПОНИИ В ЕГИПЕТ ЗАВЕРШЁН",540,330,18,Color.WHITE);button(c,rect(390,420,690,510),"НОВАЯ ИГРА",Color.rgb(247,197,59));}

    @Override public boolean onTouchEvent(MotionEvent e){float x=e.getX()*W/getWidth(),y=e.getY()*H/getHeight();int a=e.getActionMasked();if(a==MotionEvent.ACTION_DOWN){handleDown(x,y);return true;}if(a==MotionEvent.ACTION_MOVE){if(state==DODGE&&draggingSoul){soulX=clamp(x,170,810);soulY=clamp(y,445,640);}return true;}if(a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL){heldX=heldY=0;draggingSoul=false;return true;}return true;}

    private void handleDown(float x,float y){
        if(state==TITLE){if(hit(x,y,80,430,410,500)){if(prefs.contains("enemy"))load();else state=SELECT;}else if(hit(x,y,440,430,680,500)){prefs.edit().clear().apply();state=SELECT;}return;}
        if(state==SELECT){for(int i=0;i<6;i++){int col=i%3,row=i/3;if(hit(x,y,55+col*340,115+row*260,365+col*340,345+row*260)){newGame(i);return;}}return;}
        if(state==WORLD){if(setDirection(x,y,90,540))return;if(hit(x,y,890,575,1050,680)){worldAttack();return;}touchTargetX=x+cameraX;touchTargetY=y+cameraY;return;}
        if(state==DIALOGUE){dialogueStep++;if(dialogueStep>2)state=MENU;return;}
        if(state==MENU){if(y>570&&y<660){int i=(int)(x/250);if(i==0){state=ATTACK;attackCursor=0;attackDirection=1;}else if(i==1){if(!standUsed){hp=Math.min(maxHp,hp+7);standUsed=true;}beginDodge();}else if(i==2){if(itemAvailable){hp=Math.min(maxHp,hp+14);itemAvailable=false;}beginDodge();}else beginDodge();}return;}
        if(state==ATTACK){float accuracy=1-Math.abs(attackCursor-350)/350;int damage=Math.round((45+55*accuracy)*(1+power*.08f+CHARACTERS[characterIndex].power));enemyHp=Math.max(0,enemyHp-damage);if(enemyHp<=0)winBoss();else beginDodge();return;}
        if(state==DODGE){if(setDirection(x,y,875,445))return;if(hit(x,y,150,405,830,660)){draggingSoul=true;soulX=x;soulY=y;}return;}
        if(state==UPGRADE){if(y>470&&y<630){int i=(int)((x-115)/220);if(i>=0&&i<4)applyUpgrade(i);}return;}
        if(state==GAME_OVER&&hit(x,y,390,400,690,500)){hp=maxHp;startWorld();return;}
        if(state==END&&hit(x,y,390,420,690,520)){prefs.edit().clear().apply();state=SELECT;}
    }

    private boolean setDirection(float x,float y,float baseX,float baseY){if(hit(x,y,baseX,baseY,baseX+70,baseY+70)){heldY=-1;return true;}if(hit(x,y,baseX-70,baseY+70,baseX,baseY+140)){heldX=-1;return true;}if(hit(x,y,baseX,baseY+70,baseX+70,baseY+140)){heldY=1;return true;}if(hit(x,y,baseX+70,baseY+70,baseX+140,baseY+140)){heldX=1;return true;}return false;}

    private void winBoss(){if(enemyIndex==ENEMY_NAMES.length-1){prefs.edit().clear().apply();state=END;return;}enemyIndex++;upgradePoints++;hp=Math.min(maxHp,hp+10);save();state=UPGRADE;}
    private void applyUpgrade(int i){if(upgradePoints<1)return;if(i==0){vitality++;maxHp+=6;hp=Math.min(maxHp,hp+6);}if(i==1)power++;if(i==2)speed++;if(i==3)defense++;upgradePoints--;save();if(upgradePoints==0)startWorld();}
    private void newGame(int selected){characterIndex=selected;enemyIndex=0;vitality=power=speed=defense=upgradePoints=0;maxHp=40+CHARACTERS[selected].hp;hp=maxHp;save();startWorld();}
    private void startWorld(){state=WORLD;zone=0;playerX=110;playerY=enemyIndex%2==0?690:290;setGoal();spawnMobs();stateTimer=0;}

    private void save(){prefs.edit().putInt("enemy",enemyIndex).putInt("character",characterIndex).putInt("hp",hp).putInt("vitality",vitality).putInt("power",power).putInt("speed",speed).putInt("defense",defense).putInt("points",upgradePoints).apply();}
    private void load(){enemyIndex=clampInt(prefs.getInt("enemy",0),0,ENEMY_NAMES.length-1);characterIndex=clampInt(prefs.getInt("character",0),0,5);vitality=prefs.getInt("vitality",0);power=prefs.getInt("power",0);speed=prefs.getInt("speed",0);defense=prefs.getInt("defense",0);upgradePoints=prefs.getInt("points",0);maxHp=40+CHARACTERS[characterIndex].hp+vitality*6;hp=clampInt(prefs.getInt("hp",maxHp),1,maxHp);if(upgradePoints>0)state=UPGRADE;else startWorld();}

    private void drawHero(Canvas c,float x,float y,CharacterData ch,int idx,float scale){if(heroesAtlas!=null){Rect src=new Rect(idx*128,0,idx*128+128,192);float bob=(state==WORLD&&(heldX!=0||heldY!=0))?(float)Math.abs(Math.sin(stateTimer*10))*5*scale:0;p.setColor(0x55000000);c.drawOval(rect(x-31*scale,y+11*scale,x+31*scale,y+28*scale),p);c.drawBitmap(heroesAtlas,src,rect(x-32*scale,y-86*scale-bob,x+32*scale,y+10*scale-bob),p);return;}c.save();c.translate(x,y);c.scale(scale,scale);p.setColor(0x55000000);c.drawOval(rect(-30,18,30,34),p);p.setColor(ch.color);if(idx==3){c.drawOval(rect(-28,-17,27,17),p);p.setColor(0xffc89a72);c.drawCircle(22,-14,14,p);p.setColor(0xff201721);c.drawCircle(25,-18,5,p);c.drawCircle(-22,-13,6,p);}else{c.drawRoundRect(rect(-24,-38,24,25),9,9,p);p.setColor(darken(ch.color));c.drawRect(-24,8,24,25,p);p.setColor(0xffc58d73);c.drawCircle(0,-57,23,p);p.setColor(0xff251927);c.drawCircle(-8,-58,2.5f,p);c.drawCircle(8,-58,2.5f,p);p.setColor(idx==4?0xffdce7ed:idx==5?0xffa9385c:idx==2?0xff2d2022:0xff211827);Path hair=new Path();hair.moveTo(-25,-62);hair.lineTo(-18,-84);hair.lineTo(-4,-72);hair.lineTo(6,-88);hair.lineTo(15,-72);hair.lineTo(25,-82);hair.lineTo(25,-60);hair.close();c.drawPath(hair,p);p.setColor(0xfff7c53b);c.drawRect(-21,-32,21,-27,p);}c.restore();}
    private void button(Canvas c,RectF r,String label,int color){p.setColor(0x77000000);c.drawRoundRect(new RectF(r.left+5,r.top+7,r.right+5,r.bottom+7),10,10,p);p.setShader(new LinearGradient(r.left,r.top,r.left,r.bottom,lighten(color),darken(color),Shader.TileMode.CLAMP));c.drawRoundRect(r,10,10,p);p.setShader(null);strokeRect(c,r,Color.argb(190,255,255,255),2);String[] lines=label.split("\\n");for(int i=0;i<lines.length;i++)textCentered(c,lines[i],r.centerX(),r.centerY()+5+(i-(lines.length-1)/2f)*24,13,color==Color.rgb(247,197,59)?Color.rgb(8,5,10):Color.WHITE);}
    private void gradient(Canvas c,float l,float t,float r,float b,int from,int to,boolean vertical){p.setShader(new LinearGradient(l,t,vertical?l:r,vertical?b:t,from,to,Shader.TileMode.CLAMP));c.drawRect(l,t,r,b,p);p.setShader(null);}
    private int darken(int color){return Color.rgb((int)(Color.red(color)*.62f),(int)(Color.green(color)*.62f),(int)(Color.blue(color)*.62f));}
    private int lighten(int color){return Color.rgb(Math.min(255,Color.red(color)+36),Math.min(255,Color.green(color)+36),Math.min(255,Color.blue(color)+36));}
    private void fill(Canvas c,int color){c.drawColor(color);}private RectF rect(float a,float b,float d,float e){return new RectF(a,b,d,e);}private boolean hit(float x,float y,float a,float b,float d,float e){return x>=a&&x<=d&&y>=b&&y<=e;}
    private void strokeRect(Canvas c,RectF r,int color,float width){p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(width);p.setColor(color);c.drawRect(r,p);p.setStyle(Paint.Style.FILL);}
    private void text(Canvas c,String s,float x,float y,float size,int color){p.setTextSize(size);p.setColor(color);p.setTextAlign(Paint.Align.LEFT);c.drawText(s,x,y,p);}private void textRight(Canvas c,String s,float x,float y,float size,int color){p.setTextSize(size);p.setColor(color);p.setTextAlign(Paint.Align.RIGHT);c.drawText(s,x,y,p);p.setTextAlign(Paint.Align.LEFT);}private void textCentered(Canvas c,String s,float x,float y,float size,int color){p.setTextSize(size);p.setColor(color);p.setTextAlign(Paint.Align.CENTER);c.drawText(s,x,y,p);p.setTextAlign(Paint.Align.LEFT);}
    private void textWrap(Canvas c,String s,float x,float y,float max,float size,int color){String[] words=s.split(" ");String line="";float yy=y;for(String word:words){String test=line.length()==0?word:line+" "+word;p.setTextSize(size);if(p.measureText(test)>max){text(c,line,x,yy,size,color);line=word;yy+=size*1.5f;}else line=test;}text(c,line,x,yy,size,color);}
    private float clamp(float v,float lo,float hi){return Math.max(lo,Math.min(hi,v));}private int clampInt(int v,int lo,int hi){return Math.max(lo,Math.min(hi,v));}

    private static final class CharacterData{final String name,stand;final int color,hp,defense;final float power,speedBonus;CharacterData(String n,String s,int c,int h,float p,float sp,int d){name=n;stand=s;color=c;hp=h;power=p;speedBonus=sp;defense=d;}}
    private static final class MiniMob{float x,y;int hp,type;MiniMob(float xx,float yy,int h,int t){x=xx;y=yy;hp=h;type=t;}}
    private static final class Bullet{float x,y,vx,vy,speed,radius;int color,shape;boolean homing,wave;}
}
