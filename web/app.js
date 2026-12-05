(() => {
  const canvas = document.getElementById('world');
  const ctx = canvas.getContext('2d');
  const wrap = document.getElementById('canvasWrap');
  const $ = id => document.getElementById(id);
  const WORLD = {w:1900,h:1320};
  const roles = {
    builder:{label:'Builder',color:'#ff8b22',work:'building a new home',icon:'⌂'},
    gardener:{label:'Gardener',color:'#79c84a',work:'looking after the gardens',icon:'❀'},
    scholar:{label:'Scholar',color:'#48aee8',work:'reading at the library',icon:'✧'},
    artist:{label:'Artist',color:'#9b62d6',work:'making something creative',icon:'✎'},
    explorer:{label:'Explorer',color:'#f2c94c',work:'exploring the valley',icon:'⌖'},
    musician:{label:'Musician',color:'#ed8db7',work:'playing a tune in the square',icon:'♫'},
    healer:{label:'Healer',color:'#268eaa',work:'helping a neighbour feel better',icon:'✚'},
    baker:{label:'Baker',color:'#95613c',work:'making fresh bread',icon:'♨'},
    teacher:{label:'Teacher',color:'#293d71',work:'sharing something interesting',icon:'✦'},
    citizen:{label:'Citizen',color:'#929aa3',work:'enjoying a peaceful day',icon:'•'}
  };
  const firstNames=['Ari','Milo','Nia','Theo','Luna','Kai','Ivy','Ezra','Remy','Zoe','Finn','Mira','Jules','Asha','Noah','Pip','Tali','Orin','Cleo','Beau','Sage','Kiko','Rin','Eli','Nova','Ollie','Uma','Kit','Lio','Skye','Aven','Moss'];
  const lastNames=['Pebble','Willow','Brook','Fern','Cloud','Maple','Morrow','Bramble','Sunny','Thistle','Meadow','River','Pine','Clover','Dawn','Wren'];
  const roleKeys=Object.keys(roles);
  const residents=[];
  const spawnZones=[
    {id:0,x:120,y:100,w:720,h:500},
    {id:1,x:920,y:100,w:820,h:520},
    {id:2,x:120,y:740,w:720,h:470},
    {id:3,x:980,y:740,w:780,h:470}
  ];
  const camera={x:0,y:0,zoom:1};
  let selected=null,paused=false,gameTime=8*60,day=1,filter='all',search='',last=0,drag=null,toastTimer=0,feedEvents=[];
  const rand=(a,b)=>a+Math.random()*(b-a);
  const pick=a=>a[Math.floor(Math.random()*a.length)];
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  function randomName(){return pick(firstNames)+' '+pick(lastNames)}
  function zoneAt(x,y){return spawnZones.reduce((best,d)=>Math.hypot(x-(d.x+d.w/2),y-(d.y+d.h/2))<Math.hypot(x-(best.x+best.w/2),y-(best.y+best.h/2))?d:best,spawnZones[0])}
  function spawnOne(){
    const d=pick(spawnZones),role=pick(roleKeys);
    const r={id:crypto.randomUUID?crypto.randomUUID():String(Date.now()+Math.random()),name:randomName(),role,color:roles[role].color,x:rand(d.x+35,d.x+d.w-35),y:rand(d.y+35,d.y+d.h-35),vx:0,vy:0,targetX:0,targetY:0,energy:rand(55,100),happy:rand(65,99),friendship:rand(25,90),age:Math.floor(rand(18,90)),mood:pick(['Cheerful','Curious','Calm','Thoughtful','Bouncy']),activity:'wandering',timer:rand(0,4),size:rand(.82,1.16),phase:rand(0,6.28),model:Math.random()<.12?'hollow':Math.random()<.08?'pixel':'solid',zoneId:d.id,hat:false,scarf:false};
    residents.push(r);chooseTarget(r);return r;
  }
  function chooseTarget(r){
    const d=spawnZones.find(x=>x.id===r.zoneId)||zoneAt(r.x,r.y);
    const roll=Math.random();
    if(roll<.28){r.activity='socializing';const friends=residents.filter(x=>x!==r&&x.zoneId===r.zoneId);const friend=friends.length?pick(friends):r;r.targetX=friend.x+rand(-24,24);r.targetY=friend.y+rand(-24,24)}
    else if(roll<.54){r.activity='working';r.targetX=rand(d.x+50,d.x+d.w-50);r.targetY=rand(d.y+50,d.y+d.h-50)}
    else if(roll<.76){r.activity='relaxing';r.targetX=rand(d.x+50,d.x+d.w-50);r.targetY=rand(d.y+50,d.y+d.h-50)}
    else{r.activity='wandering';r.targetX=rand(d.x+30,d.x+d.w-30);r.targetY=rand(d.y+30,d.y+d.h-30)}
    r.timer=rand(3,9);
  }
  
  const CAST=[
    ['tsc','The Second Coming','#ff6600','hollow',true,150,0],
    ['tco','The Chosen One','#000000','hollow',true,170,1],
    ['tdl','The Dark Lord','#ff0000','hollow',true,160,1],
    ['victim','victim','#343434','hollow',false,125,1],
    ['red','Red','#ff0000','solid',true,115,0],
    ['blue','Blue','#0000ff','solid',true,115,0],
    ['green','Green','#00c83c','solid',true,115,0],
    ['yellow','Yellow','#ffe600','solid',true,120,0],
    ['purple','Purple','#9b62d6','solid',true,125,0],
    ['agent','Agent','#454b55','agent',true,125,1],
    ['ballista','Ballista','#c5c8ce','pixel',true,120,1],
    ['primal','Primal','#95613c','rough',true,145,1],
    ['hazard','Hazard','#55585d','hazard',true,135,1],
    ['mitsi','Mitsi','#f3f0e8','mitsi',false,105,0],
    ['corn_dog','Corn Dog Guy','#9b673f','solid',false,105,0],
    ['rocket_worker','Rocket Co. Worker','#aeb4ba','worker',false,100,0]
  ];
  const fighters=[],combatFX=[];let selectedFighter=null,autoBattle=true;
  function createFighter(d){let [id,name,color,model,special,hp,team]=d,old=fighters.find(f=>f.id===id);if(old){old.active=true;old.hp=old.maxHp;return old}let f={id,name,color,model,special,maxHp:hp,hp,x:(team===0?520:1320)+rand(-110,110),y:620+rand(-150,150),vx:0,phase:rand(0,6),facing:1,active:true,team,targetId:null,cooldown:0,skillCooldown:rand(1,3),effect:0,stun:0,wins:0,brain:newBrain(),lastEnemyHp:null,lastSelfHp:hp};fighters.push(f);return f}
  function newBrain(){return{w1:Array.from({length:8},()=>Array.from({length:6},()=>Math.random()*.8-.4)),b1:Array.from({length:8},()=>Math.random()*.2-.1),w2:Array.from({length:3},()=>Array.from({length:8},()=>Math.random()*.7-.35)),b2:[0,0,0],last:null}}
  function nnForward(brain,features){const h=brain.w1.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*features[j],brain.b1[i])));const o=brain.w2.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*h[j],brain.b2[i])));brain.last={h,o};return o}
  function nnLearn(brain,reward){if(!brain.last)return;const {h,o}=brain.last,rate=.012*clamp(reward,-1,1);for(let i=0;i<3;i++){const grad=(1-o[i]*o[i])*rate;for(let j=0;j<8;j++)brain.w2[i][j]=clamp(brain.w2[i][j]+grad*h[j],-2,2);brain.b2[i]=clamp(brain.b2[i]+grad,-2,2)}brain.last=null}
  function seedCast(){CAST.forEach(d=>createFighter(d));selectedFighter=fighters[0];renderCastRoster()}
  function renderCastRoster(){let el=$('castRoster');el.innerHTML=CAST.map(d=>{let f=fighters.find(x=>x.id===d[0]);return '<button class="cast-chip '+(f&&f.active?'active':'off')+' '+(selectedFighter&&selectedFighter.id===d[0]?'selected':'')+'" data-cast="'+d[0]+'"><i class="swatch" style="background:'+d[2]+'"></i>'+d[1]+'</button>'}).join('');el.querySelectorAll('[data-cast]').forEach(b=>b.onclick=()=>{let d=CAST.find(x=>x[0]===b.dataset.cast),f=fighters.find(x=>x.id===d[0]);if(!f)f=createFighter(d);else{f.active=true;f.hp=f.maxHp}selectedFighter=f;renderCastRoster();renderFighterProfile();draw()});$('castCount').textContent=fighters.filter(f=>f.active).length+' active'}
  function renderFighterProfile(){
    let f=selectedFighter;if(!f)return;
    const targetOptions=fighters.filter(x=>x.active&&x!==f).map(x=>'<option value="'+x.id+'" '+(f.targetId===x.id?'selected':'')+'>'+x.name+' · Team '+(x.team?'Blue':'Orange')+'</option>').join('');
    const targetLabel=f.targetId==='none'?'No target':f.targetId?((fighters.find(x=>x.id===f.targetId)||{}).name||'Unavailable'):'Nearest opponent';
    $('profileCard').innerHTML='<div class="empty-avatar" style="background:'+f.color+'">'+f.name[0]+'</div><h2>'+f.name+'</h2><p>Animation vs Animator fighter · '+(f.special?'Special ability':'Standard fighter')+'</p><div class="profile-tags"><span>Team '+(f.team?'Blue':'Orange')+'</span><span>'+(f.active?'Active':'Disabled')+'</span></div><div class="profile-stats"><div><b>'+Math.ceil(f.hp)+'/'+f.maxHp+'</b><small>Health</small></div><div><b>'+f.wins+'</b><small>Wins</small></div></div><div class="target-control"><label for="fighterTarget">ATTACK TARGET</label><select id="fighterTarget"><option value="auto" '+(f.targetId===null?'selected':'')+'>Nearest opponent (auto)</option><option value="none" '+(f.targetId==='none'?'selected':'')+'>Nobody · hold fire</option>'+targetOptions+'</select><small>Choose exactly who '+f.name+' follows and challenges. Any active fighter can be selected.</small></div>';
    const select=$('fighterTarget');select.onchange=()=>{f.targetId=select.value==='auto'?null:select.value;showToast(f.name+' target: '+(f.targetId==='none'?'Nobody':f.targetId===null?'Nearest opponent':(fighters.find(x=>x.id===f.targetId)||{}).name||'Selected fighter'));renderFighterProfile();draw()};
  }
  function enemyOf(f){
    if(!f||f.targetId==='none')return null;
    if(f.targetId){const chosen=fighters.find(x=>x.id===f.targetId&&x.active&&x!==f);return chosen||null}
    return fighters.filter(x=>x.active&&x!==f&&x.team!==f.team).sort((a,b)=>Math.hypot(a.x-f.x,a.y-f.y)-Math.hypot(b.x-f.x,b.y-f.y))[0];
  }
  function hitFighter(t,n,src){
    if(!t||!t.active)return;
    t.hp=Math.max(0,t.hp-n);t.stun=.2;t.effect=.55;t.vx+=(src.x<t.x?1:-1)*3;
    burstFX(t.x,t.y-24,t.color,1);
    if(t.hp<=0){t.active=false;if(src)src.wins++;feed('✦',(src?src.name+' won':'Fighter disabled'),t.name+' can be summoned again.');renderCastRoster();if(selectedFighter===t){selectedFighter=src||fighters.find(x=>x.active);renderFighterProfile()}}
  }
  function fighterAttack(f,t){
    if(!f||!f.active||!t||!t.active||f.cooldown>0)return;
    f.cooldown=.6;f.facing=t.x>=f.x?1:-1;f.effect=.3;
    slashFX(f,t);hitFighter(t,9+Math.random()*4,f);
  }
  function fighterSkill(f){
    if(!f||!f.active||!f.special||f.skillCooldown>0){showToast('Special is not ready');return}
    let t=enemyOf(f);f.skillCooldown=5;f.effect=1.1;burstFX(f.x,f.y-26,f.color,1.7);
    if(t){burstFX(t.x,t.y-24,'#f5d36b',1.7);hitFighter(t,f.id==='tsc'?23:16,f)}
    if(f.id==='blue')f.hp=Math.min(f.maxHp,f.hp+20);
    if(f.id==='green')fighters.filter(x=>x.active&&x.team===f.team).forEach(x=>x.hp=Math.min(x.maxHp,x.hp+12));
    if(f.id==='purple'){f.vx+=f.facing*12;f.vy=-9}
    showToast(f.name+' used a special ability');renderFighterProfile();
  }
  function burstFX(x,y,color,scale=1){
    combatFX.push({kind:'burst',x,y,color,age:0,duration:.48,scale});
    for(let i=0;i<11;i++){const a=Math.PI*2*i/11+Math.random()*.2,spd=(24+Math.random()*42)*scale;combatFX.push({kind:'spark',x,y,color,age:0,duration:.32+Math.random()*.22,vx:Math.cos(a)*spd,vy:Math.sin(a)*spd,size:1.5+Math.random()*2.2})}
  }
  function slashFX(a,b){
    combatFX.push({kind:'slash',x1:a.x,y1:a.y-25,x2:b.x,y2:b.y-25,color:a.color,age:0,duration:.22});
  }
  function updateCombatFX(dt){
    for(let i=combatFX.length-1;i>=0;i--){const fx=combatFX[i];fx.age+=dt;if(fx.kind==='spark'){fx.x+=fx.vx*dt;fx.y+=fx.vy*dt;fx.vx*=.94;fx.vy*=.94}if(fx.age>=fx.duration)combatFX.splice(i,1)}
  }
  function drawCombatFX(){
    for(const fx of combatFX){
      const p=clamp(fx.age/fx.duration,0,1),fade=1-p;
      ctx.save();ctx.globalAlpha=fade;
      if(fx.kind==='burst'){
        ctx.strokeStyle=fx.color;ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(fx.x,fx.y,5+p*27*fx.scale,0,Math.PI*2);ctx.stroke();
        ctx.strokeStyle='#fff7d4';ctx.lineWidth=1.4;
        for(let i=0;i<8;i++){const a=i*Math.PI/4+p*.22,r1=8+p*8,r2=17+p*25;ctx.beginPath();ctx.moveTo(fx.x+Math.cos(a)*r1,fx.y+Math.sin(a)*r1);ctx.lineTo(fx.x+Math.cos(a)*r2,fx.y+Math.sin(a)*r2);ctx.stroke()}
      }else if(fx.kind==='spark'){
        ctx.fillStyle=fx.color;ctx.beginPath();ctx.arc(fx.x,fx.y,fx.size*fade,0,Math.PI*2);ctx.fill();
        ctx.strokeStyle='#fff';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(fx.x-3,fx.y);ctx.lineTo(fx.x+3,fx.y);ctx.moveTo(fx.x,fx.y-3);ctx.lineTo(fx.x,fx.y+3);ctx.stroke();
      }else if(fx.kind==='slash'){
        ctx.strokeStyle=fx.color;ctx.lineWidth=4*(1-p)+.5;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(fx.x1,fx.y1-10);ctx.quadraticCurveTo((fx.x1+fx.x2)/2,Math.min(fx.y1,fx.y2)-38,fx.x2,fx.y2-8);ctx.stroke();
        ctx.strokeStyle='#fff';ctx.lineWidth=1.4;ctx.beginPath();ctx.moveTo(fx.x1,fx.y1-10);ctx.quadraticCurveTo((fx.x1+fx.x2)/2,Math.min(fx.y1,fx.y2)-38,fx.x2,fx.y2-8);ctx.stroke();
      }
      ctx.restore();
    }
  }
  function drawFighter(f){
    if(!f.active)return;
    ctx.save();
    ctx.translate(f.x,f.y+Math.sin(f.phase*2)*1.2);
    ctx.scale(f.facing||1,1);
    const stature=f.id==='ballista'?.72:(['tco','tdl','victim','agent','primal'].includes(f.id)?1.16:1);
    ctx.scale(stature,stature);
    const bob=Math.sin(f.phase*3)*1.3,walk=Math.sin(f.phase*2.3)*4.5;
    const ink=f.color;
    const line=f.model==='pixel'?4:f.model==='rough'?4.4:3.2;
    if(selectedFighter===f){ctx.strokeStyle='#e8c86a';ctx.lineWidth=1.8;ctx.setLineDash([4,3]);ctx.beginPath();ctx.ellipse(0,-23,17,36,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])}
    if(f.effect>0){ctx.strokeStyle=f.color;ctx.globalAlpha=.65;ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(0,-25,18+(1-f.effect)*15,0,Math.PI*2);ctx.stroke();ctx.globalAlpha=1}
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=ink;ctx.lineWidth=line;
    if(f.model==='pixel')ctx.scale(.78,.78);else if(f.model==='rough')ctx.scale(1.08,1.08);
    if(f.model==='pixel'){
      ctx.lineCap='square';ctx.lineJoin='miter';ctx.lineWidth=4;
      ctx.beginPath();ctx.moveTo(0,-30+bob);ctx.lineTo(0,-11);ctx.moveTo(0,-24+bob);ctx.lineTo(-8,-17);ctx.lineTo(-8,-12);ctx.moveTo(0,-24+bob);ctx.lineTo(8,-17);ctx.lineTo(8,-12);ctx.moveTo(0,-11);ctx.lineTo(-5+walk,-1);ctx.moveTo(0,-11);ctx.lineTo(5-walk,-1);ctx.stroke();
    }else if(f.model==='rough'){
      ctx.lineWidth=4.6;ctx.beginPath();ctx.moveTo(-1,-31+bob);ctx.lineTo(1,-25);ctx.lineTo(-1,-17);ctx.lineTo(1,-9);ctx.moveTo(-1,-24+bob);ctx.lineTo(-11,-18);ctx.lineTo(-7,-12);ctx.moveTo(-1,-24+bob);ctx.lineTo(9,-17);ctx.lineTo(7,-11);ctx.moveTo(1,-9);ctx.lineTo(-7+walk,-1);ctx.moveTo(1,-9);ctx.lineTo(7-walk,-1);ctx.stroke();
    }else{
      ctx.beginPath();ctx.moveTo(0,-30+bob);ctx.lineTo(0,-10);ctx.moveTo(0,-24+bob);ctx.lineTo(-9,-15);ctx.moveTo(0,-24+bob);ctx.lineTo(9,-15);ctx.moveTo(0,-10);ctx.lineTo(-6+walk,-1);ctx.moveTo(0,-10);ctx.lineTo(6-walk,-1);ctx.stroke();
    }
    // Artificial figures have open, unfilled heads; solid Internet figures have filled heads.
    const headY=-39+bob,headR=f.model==='pixel'?6.5:7.2;
    if(f.model==='hazard'){
      ctx.fillStyle='#f1d36e';ctx.strokeStyle='#30343a';ctx.lineWidth=2;
      ctx.beginPath();ctx.moveTo(0,headY-9);ctx.lineTo(9,headY);ctx.lineTo(0,headY+9);ctx.lineTo(-9,headY);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.strokeStyle='#30343a';ctx.lineWidth=2.4;ctx.beginPath();ctx.moveTo(0,headY-4);ctx.lineTo(0,headY+2);ctx.moveTo(0,headY+5);ctx.lineTo(0,headY+5.5);ctx.stroke();
    }else if(f.model==='hollow'){
      ctx.strokeStyle=f.color;ctx.lineWidth=f.id==='tdl'?2.1:2.5;ctx.beginPath();
      if(f.id==='tsc'){
        ctx.moveTo(-6,headY-8);ctx.quadraticCurveTo(-7,headY-12,1,headY-11);ctx.quadraticCurveTo(8,headY-10,7,headY-4);ctx.lineTo(8,headY+4);ctx.quadraticCurveTo(7,headY+10,-1,headY+10);ctx.quadraticCurveTo(-9,headY+9,-8,headY+2);ctx.closePath();
      }else if(f.id==='tco'){
        ctx.moveTo(-7,headY-3);ctx.quadraticCurveTo(-9,headY-10,-3,headY-10);ctx.quadraticCurveTo(0,headY-13,3,headY-10);ctx.quadraticCurveTo(9,headY-11,8,headY-3);ctx.quadraticCurveTo(10,headY+7,2,headY+9);ctx.quadraticCurveTo(-8,headY+10,-8,headY+2);ctx.closePath();
      }else if(f.id==='tdl'){ctx.ellipse(0,headY,5.8,8.5,0,0,Math.PI*2)}
      else{ctx.ellipse(0,headY,7.2,8.2,0,0,Math.PI*2)}
      ctx.stroke();
    }else if(f.model==='agent'){
      ctx.fillStyle='#f5f5f2';ctx.strokeStyle=f.color;ctx.lineWidth=1.8;ctx.beginPath();ctx.arc(0,headY,7.2,0,Math.PI*2);ctx.fill();ctx.stroke();
    }else if(f.model==='pixel'){
      ctx.fillStyle=f.color;ctx.fillRect(-6,headY-6,12,12);ctx.strokeStyle='#242424';ctx.lineWidth=1.5;ctx.strokeRect(-6,headY-6,12,12);
    }else{
      ctx.fillStyle=f.color;ctx.strokeStyle=f.color;ctx.lineWidth=1.4;ctx.beginPath();ctx.arc(0,headY,headR,0,Math.PI*2);ctx.fill();ctx.stroke();
    }
    if(f.id==='tdl'){ctx.fillStyle='#151515';ctx.beginPath();ctx.arc(-9,-15,2.4,0,Math.PI*2);ctx.arc(9,-15,2.4,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#151515';ctx.lineWidth=2.3;ctx.beginPath();ctx.moveTo(-8,-17);ctx.lineTo(-10,-13);ctx.moveTo(8,-17);ctx.lineTo(10,-13);ctx.stroke()}
    if(f.model==='agent'){
      ctx.fillStyle='#20242a';ctx.fillRect(-7,headY-2,6,3);ctx.fillRect(1,headY-2,6,3);ctx.strokeStyle='#20242a';ctx.lineWidth=1.3;ctx.beginPath();ctx.moveTo(-1,headY-1);ctx.lineTo(1,headY-1);ctx.stroke();
      // Tiny floating editor-tool glyph, a visual nod to Agent's toolbar.
      ctx.fillStyle='#edf0f2';ctx.strokeStyle='#59636c';ctx.lineWidth=1;ctx.fillRect(13,-29,13,18);ctx.strokeRect(13,-29,13,18);ctx.fillStyle='#65717b';ctx.fillRect(16,-25,7,2);ctx.fillRect(16,-21,7,2);
    }
    if(f.model==='mitsi'){
      ctx.fillStyle='#c9cbd0';ctx.strokeStyle='#565b63';ctx.lineWidth=1.2;
      ctx.beginPath();ctx.moveTo(-7,-24);ctx.lineTo(7,-24);ctx.lineTo(13,-7);ctx.lineTo(-13,-7);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.strokeStyle='#45464b';ctx.lineWidth=3.5;ctx.beginPath();ctx.moveTo(-2,headY-5);ctx.quadraticCurveTo(-13,headY-13,-14,headY+1);ctx.quadraticCurveTo(-13,headY+9,-5,headY+7);ctx.stroke();
      ctx.beginPath();ctx.moveTo(-5,headY+5);ctx.quadraticCurveTo(1,headY+13,7,headY+9);ctx.stroke();
    }
    if(f.model==='crown'){
      ctx.fillStyle='#f4c64d';ctx.strokeStyle='#8c6328';ctx.lineWidth=1.1;ctx.beginPath();ctx.moveTo(-10,headY-7);ctx.lineTo(-8,headY-15);ctx.lineTo(-2,headY-9);ctx.lineTo(1,headY-17);ctx.lineTo(5,headY-9);ctx.lineTo(10,headY-14);ctx.lineTo(9,headY-6);ctx.closePath();ctx.fill();ctx.stroke();
    }
    if(f.model==='worker'){
      ctx.strokeStyle='#dce1e5';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(-4,-25);ctx.lineTo(0,-20);ctx.lineTo(4,-25);ctx.stroke();
      ctx.fillStyle='#dce1e5';ctx.fillRect(11,-17,7,7);
    }
    if(f.id==='primal'){
      ctx.strokeStyle='#b78a5b';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(-7,-31);ctx.lineTo(-11,-28);ctx.moveTo(5,-27);ctx.lineTo(10,-30);ctx.moveTo(-5,-13);ctx.lineTo(-10,-9);ctx.stroke();
    }
    if(f.id==='king_orange'){
      ctx.fillStyle='#f4c64d';ctx.fillRect(-7,-18,14,2);ctx.fillRect(-5,-16,10,2);
    }
    ctx.fillStyle='#e7efff';ctx.font='600 8px DM Sans';ctx.textAlign='center';ctx.fillText(f.name,0,-58);
    ctx.fillStyle='#47545b';ctx.fillRect(-12,8,24,3);ctx.fillStyle=f.hp/f.maxHp>.5?'#8fcf74':'#e48c76';ctx.fillRect(-12,8,24*Math.max(0,f.hp/f.maxHp),3);
    ctx.restore();
  }
  function updateFighters(dt){for(let f of fighters){if(!f.active)continue;f.phase+=dt*5;f.cooldown=Math.max(0,f.cooldown-dt);f.skillCooldown=Math.max(0,f.skillCooldown-dt);f.effect=Math.max(0,f.effect-dt);f.stun=Math.max(0,f.stun-dt);if(Math.abs(f.vy)>.01){f.y+=f.vy*dt;f.vy+=34*dt;if(f.y>610){f.y=610;f.vy=0}}if(!autoBattle||f.stun>0){f.x=clamp(f.x+f.vx*dt*22,45,WORLD.w-45);f.vx*=.88;continue}let t=enemyOf(f);if(!t)continue;let dx=t.x-f.x,dy=t.y-f.y,dist=Math.hypot(dx,dy)||1;f.facing=dx>=0?1:-1;if(f.lastEnemyHp!==null)nnLearn(f.brain,((f.lastEnemyHp-t.hp)-(f.lastSelfHp-f.hp)*1.2)/Math.max(1,f.maxHp));f.lastEnemyHp=t.hp;f.lastSelfHp=f.hp;let out=nnForward(f.brain,[clamp(dx/260,-1,1),clamp(dy/160,-1,1),f.hp/f.maxHp*2-1,t.hp/t.maxHp*2-1,clamp(f.cooldown/1.5,0,1),0]);if(dist>44){let speed=31+Math.max(0,out[1])*27;f.vx+=(dx/dist*speed-f.vx)*Math.min(1,dt*2.4);f.x+=f.vx*dt;f.y+=clamp(dy/dist*speed*dt,-12,12)}else if(f.cooldown<=0&&out[0]>-.45)fighterAttack(f,t);if(f.special&&f.skillCooldown<=0&&dist<165&&out[2]>-.25)fighterSkill(f);f.x=clamp(f.x,45,WORLD.w-45);f.y=clamp(f.y,430,850)}updateCombatFX(dt)}

  function seed(){for(let i=0;i<320;i++)spawnOne();feed('⌁','Connection established','Hundreds of stick figures are moving through the network.');feed('▣','Digital space is active','The network is full of independent figures.');}
  function feed(icon,title,detail){feedEvents.unshift({icon,title,detail,time:Math.floor(gameTime/60)+':'+String(Math.floor(gameTime%60)).padStart(2,'0')});feedEvents=feedEvents.slice(0,5);renderFeed()}
  function renderFeed(){$('activityFeed').innerHTML=feedEvents.map(e=>'<div class="activity-item"><span class="activity-icon">'+e.icon+'</span><div><b>'+e.title+'</b><br>'+e.detail+'<small>Day '+day+' · '+e.time+'</small></div></div>').join('')}
  function showToast(s){const el=$('toast');el.textContent=s;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),1900)}
  function resize(){const rect=wrap.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,2);canvas.width=Math.floor(rect.width*dpr);canvas.height=Math.floor(rect.height*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);draw()}
  function worldPoint(sx,sy){return{x:(sx-camera.x)/camera.zoom,y:(sy-camera.y)/camera.zoom}}
  function screenPoint(x,y){return{x:x*camera.zoom+camera.x,y:y*camera.zoom+camera.y}}
  function roundRect(x,y,w,h,r,fill,stroke){ctx.beginPath();ctx.roundRect(x,y,w,h,r);if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=2;ctx.stroke()}}
  function ellipse(x,y,rx,ry,color){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fillStyle=color;ctx.fill()}
  function drawTree(x,y,s=1){ctx.save();ctx.translate(x,y);ctx.scale(s,s);ellipse(0,13,13,5,'#6d8058');roundRect(-3,-7,6,22,2,'#80694a');ellipse(0,-17,16,19,'#527b55');ellipse(-9,-23,9,11,'#689463');ellipse(8,-25,10,12,'#719e69');ctx.restore()}
  function drawHouse(x,y,w=76,h=62,color='#e9d0a0'){ctx.fillStyle='#94765b';ctx.fillRect(x-w/2,y-h/2+12,w,h-12);ctx.beginPath();ctx.moveTo(x-w/2-8,y-h/2+14);ctx.lineTo(x,y-h/2-20);ctx.lineTo(x+w/2+8,y-h/2+14);ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.fillStyle='#52665a';ctx.fillRect(x-8,y+4,16,26);ctx.fillStyle='#a8c4b0';ctx.fillRect(x-29,y-5,12,13);ctx.fillRect(x+17,y-5,12,13)}
  function drawVirabot(x,y,phase,scale=1){
    ctx.save();ctx.translate(x,y);ctx.rotate(Math.sin(phase)*.12);ctx.scale(scale,scale);
    ctx.strokeStyle='#9f2831';ctx.lineWidth=3;ctx.lineCap='round';
    for(let i=0;i<4;i++){const side=i<2?-1:1,dy=(i%2)*7-3;ctx.beginPath();ctx.moveTo(side*5,dy);ctx.lineTo(side*15,dy-8);ctx.lineTo(side*19,dy+2);ctx.stroke()}
    ctx.fillStyle='#d82e3a';ctx.strokeStyle='#661d28';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,0,10,7,0,0,Math.PI*2);ctx.fill();ctx.stroke();
    ctx.fillStyle='#ffd36b';ctx.beginPath();ctx.arc(-4,-2,1.7,0,Math.PI*2);ctx.arc(4,-2,1.7,0,Math.PI*2);ctx.fill();ctx.restore();
  }
  function drawWorld(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    ctx.clearRect(0,0,w,h);ctx.save();ctx.translate(camera.x,camera.y);ctx.scale(camera.zoom,camera.zoom);
    const bg=ctx.createLinearGradient(0,0,WORLD.w,WORLD.h);bg.addColorStop(0,'#101629');bg.addColorStop(.48,'#1c2140');bg.addColorStop(1,'#111b30');ctx.fillStyle=bg;ctx.fillRect(0,0,WORLD.w,WORLD.h);
    for(let i=0;i<150;i++){const x=(i*173+37)%WORLD.w,y=(i*257+83)%WORLD.h,r=1+(i%3)*.55;ctx.fillStyle=i%4===0?'rgba(110,205,255,.55)':'rgba(206,222,255,.35)';ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()}
    ctx.strokeStyle='rgba(88,167,255,.12)';ctx.lineWidth=1;
    for(let x=0;x<=WORLD.w;x+=64){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,WORLD.h);ctx.stroke()}
    for(let y=0;y<=WORLD.h;y+=64){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(WORLD.w,y);ctx.stroke()}
    ctx.strokeStyle='rgba(88,203,255,.25)';ctx.lineWidth=3;
    for(let i=0;i<9;i++){const y=140+i*135;ctx.beginPath();ctx.moveTo(-20,y);ctx.bezierCurveTo(450,y-110,850,y+110,1940,y-55);ctx.stroke()}
    // Floating desktop window, echoing the Animator's computer.
    ctx.save();ctx.shadowColor='#54aaff';ctx.shadowBlur=28;roundRect(130,190,570,365,18,'#202a45','#6e9dce');ctx.restore();
    roundRect(130,190,570,36,14,'#354763');ctx.fillStyle='#f1f5fb';for(let i=0;i<3;i++){ctx.beginPath();ctx.arc(151+i*18,208,4,0,Math.PI*2);ctx.fill()}
    roundRect(155,246,520,286,8,'#17233a');ctx.fillStyle='#243d63';ctx.fillRect(170,260,490,34);
    for(let i=0;i<6;i++){const x=180+(i%3)*150,y=320+Math.floor(i/3)*92,colors=['#e66a69','#e7c35d','#71c7a0','#65a7df','#a88ce0','#e49b5e'];roundRect(x,y,116,66,8,colors[i]);ctx.fillStyle='rgba(255,255,255,.65)';ctx.fillRect(x+14,y+17,55,4);ctx.fillRect(x+14,y+29,78,3)}
    // Bright geometric server complex, with no invented place labels.
    ctx.save();ctx.shadowColor='#9acbff';ctx.shadowBlur=30;ctx.fillStyle='#dce7f4';ctx.beginPath();ctx.moveTo(1210,330);ctx.lineTo(1420,220);ctx.lineTo(1640,330);ctx.lineTo(1640,700);ctx.lineTo(1210,700);ctx.closePath();ctx.fill();ctx.restore();
    ctx.fillStyle='#aabbd0';ctx.fillRect(1240,365,370,335);ctx.fillStyle='#263c5c';ctx.fillRect(1270,390,310,280);
    for(let i=0;i<5;i++){ctx.fillStyle=i%2?'#6eb7df':'#85d5df';ctx.fillRect(1290+i*56,420,34,210);ctx.fillStyle='rgba(255,255,255,.7)';for(let j=0;j<7;j++)ctx.fillRect(1297+i*56,432+j*26,20,3)}
    // Translucent containment chamber.
    ctx.save();ctx.shadowColor='#d7f1ff';ctx.shadowBlur=18;roundRect(820,760,270,230,12,'rgba(220,237,255,.12)','#c8d8e8');ctx.restore();
    roundRect(842,782,226,186,6,'rgba(242,248,255,.08)','#8ba7c6');ctx.strokeStyle='rgba(226,242,255,.7)';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(955,782);ctx.lineTo(955,968);ctx.stroke();
    for(let i=0;i<24;i++){const x=760+(i*149)%1020,y=90+(i*211)%1110;ctx.strokeStyle='rgba(98,196,255,.28)';ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,5+(i%3)*2,0,Math.PI*2);ctx.stroke();ctx.fillStyle='rgba(115,205,255,.4)';ctx.beginPath();ctx.arc(x,y,2,0,Math.PI*2);ctx.fill()}
    for(let i=0;i<14;i++)drawVirabot(760+(i*127)%1050,120+(i*191)%1080,i*.72,.72+(i%3)*.12);
    for(const r of residents){if(filter!=='all'&&r.model!==filter)continue;if(search&&!r.name.toLowerCase().includes(search))continue;drawStick(r)}
    for(const f of fighters)drawFighter(f);
    if(selectedFighter&&selectedFighter.active){const target=enemyOf(selectedFighter);if(target){ctx.save();ctx.strokeStyle=selectedFighter.color;ctx.globalAlpha=.72;ctx.lineWidth=2;ctx.setLineDash([7,6]);ctx.beginPath();ctx.moveTo(selectedFighter.x,selectedFighter.y-22);ctx.lineTo(target.x,target.y-22);ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#edf5ff';ctx.font='600 10px DM Sans';ctx.fillText('TARGET: '+target.name,(selectedFighter.x+target.x)/2,(selectedFighter.y+target.y)/2-34);ctx.restore()}}
    drawCombatFX();ctx.restore();
  }
  function drawStick(r){
    ctx.save();ctx.translate(r.x,r.y+Math.sin(r.phase)*1.2);ctx.scale(r.size,r.size);
    const bob=Math.sin(r.phase*2)*1.1,leg=Math.sin(r.phase*1.8)*3.5,arm=Math.cos(r.phase*1.8)*2.5;
    if(selected===r){ctx.strokeStyle='#d8a64c';ctx.lineWidth=1.6;ctx.setLineDash([3,3]);ctx.beginPath();ctx.ellipse(0,-15,13,22,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])}
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=r.color;ctx.lineWidth=2.8;
    ctx.beginPath();ctx.moveTo(0,-23+bob);ctx.lineTo(0,-8);ctx.moveTo(0,-19+bob);ctx.lineTo(-8,-11+arm);ctx.moveTo(0,-19+bob);ctx.lineTo(8,-11-arm);ctx.moveTo(0,-8);ctx.lineTo(-5+leg,-1);ctx.moveTo(0,-8);ctx.lineTo(5-leg,-1);ctx.stroke();
    ctx.fillStyle=r.color;ctx.strokeStyle=r.color;ctx.lineWidth=1.6;ctx.beginPath();ctx.arc(0,-29+bob,6.7,0,Math.PI*2);ctx.fill();ctx.stroke();
    if(r.model==='hollow'){ctx.fillStyle='#f2f3ee';ctx.beginPath();ctx.arc(0,-29+bob,5.1,0,Math.PI*2);ctx.fill()}
    if(r.model==='pixel'){ctx.fillStyle=r.color;ctx.fillRect(-5,-34+bob,10,10)}
    if(selected===r){ctx.fillStyle='#24313b';ctx.font='600 8px DM Sans';ctx.textAlign='center';ctx.fillText(r.name.split(' ')[0],0,-43)}
    ctx.restore();
  }
  function draw(){drawWorld()}
  function update(dt){
    if(paused)return;
    gameTime+=dt*5.5;if(gameTime>=1440){gameTime-=1440;day++;feed('🌅','A new morning','The valley wakes up for another day.')}
    updateFighters(dt);
    for(const r of residents){
      r.phase+=dt*5;r.timer-=dt;
      if(r.timer<=0||Math.hypot(r.targetX-r.x,r.targetY-r.y)<8)chooseTarget(r);
      const dx=r.targetX-r.x,dy=r.targetY-r.y,dist=Math.hypot(dx,dy)||1;
      const pace=r.activity==='relaxing'?12:r.activity==='working'?20:27;
      const desiredX=dx/dist*pace,desiredY=dy/dist*pace;
      r.vx+=(desiredX-r.vx)*Math.min(1,dt*2.6);r.vy+=(desiredY-r.vy)*Math.min(1,dt*2.6);
      r.x=clamp(r.x+r.vx*dt,35,WORLD.w-35);r.y=clamp(r.y+r.vy*dt,45,WORLD.h-35);
      r.energy=clamp(r.energy-dt*(r.activity==='working'?.45:.12),8,100);
      r.happy=clamp(r.happy+dt*(r.activity==='socializing'?.8:r.activity==='relaxing'?.5:-.08),25,100);
      if(Math.random()<dt*.012){r.happy=clamp(r.happy+rand(-2,3),25,100)}
    }
    if(Math.random()<dt*.04){const r=pick(residents);feed(pick(['☀','✿','♫','⌂','✧']),r.name+' is '+pick(['making a new friend','taking a little break','sharing a good idea','exploring somewhere new']),'Outernet resident')}
  }
  function updateHud(){
    $('population').textContent=residents.length;$('happiness').textContent=Math.round(residents.reduce((a,r)=>a+r.happy,0)/residents.length)+'%';
    $('clock').textContent='Day '+day+' · '+String(Math.floor(gameTime/60)).padStart(2,'0')+':'+String(Math.floor(gameTime%60)).padStart(2,'0');
    $('visibleCount').textContent=filtered().length+' residents';
  }
  function filtered(){return residents.filter(r=>(filter==='all'||r.model===filter)&&(!search||r.name.toLowerCase().includes(search)))}
  function renderResidents(){
    const arr=filtered().slice().sort((a,b)=>a.name.localeCompare(b.name)).slice(0,45);
    $('residentList').innerHTML=arr.map(r=>'<button class="resident-row '+(selected===r?'selected':'')+'" data-id="'+r.id+'"><span class="mini-avatar" style="background:'+r.color+'">'+r.name[0]+'</span><span class="resident-meta"><strong>'+r.name+'</strong><small>'+'Outernet resident'+'</small></span><span class="resident-mood">'+(r.happy>85?'✦':r.happy>65?'☺':'◌')+'</span></button>').join('');
    $('residentList').querySelectorAll('[data-id]').forEach(el=>el.addEventListener('click',()=>select(residents.find(r=>r.id===el.dataset.id))));
    updateHud();
  }
  function select(r){selected=r||null;if(!r){$('profileCard').innerHTML='<div class="empty-avatar">?</div><h2>Meet someone</h2><p>Choose any stick figure in the world to see what they\'re up to.</p>'}else{
    const role=roles[r.role];$('profileCard').innerHTML='<canvas class="profile-avatar" width="100" height="90"></canvas><h2>'+r.name+'</h2><p>'+role.label+'. '+r.name.split(' ')[0]+' is '+r.activity+'.</p><div class="profile-tags"><span>'+r.mood+'</span><span>'+r.activity+'</span></div><div class="profile-stats"><div><b>'+Math.round(r.happy)+'%</b><small>Happiness</small></div><div><b>'+Math.round(r.energy)+'%</b><small>Energy</small></div></div>';
    const c=$('profileCard').querySelector('canvas').getContext('2d');c.translate(50,75);c.scale(2,2);c.strokeStyle='#28352d';c.lineWidth=2.4;c.lineCap='round';c.beginPath();c.moveTo(0,-23);c.lineTo(0,-8);c.moveTo(0,-19);c.lineTo(-8,-11);c.moveTo(0,-19);c.lineTo(8,-11);c.moveTo(0,-8);c.lineTo(-5,0);c.moveTo(0,-8);c.lineTo(5,0);c.stroke();c.fillStyle=r.color;c.beginPath();c.arc(0,-30,7,0,Math.PI*2);c.fill();c.fillStyle=r.color;c.beginPath();c.arc(0,-14,2.3,0,Math.PI*2);c.fill();
  }renderResidents();draw()}
  function tick(t){const dt=Math.min(.04,(t-last)/1000||0);last=t;update(dt);draw();if(Math.floor(t/500)!==Math.floor((t-dt*1000)/500)){updateHud();if(selected)selectProfileOnly()}requestAnimationFrame(tick)}
  function selectProfileOnly(){if(!selected)return;const p=$('profileCard');const tags=p.querySelector('.profile-tags');if(tags){tags.children[1].textContent=selected.activity;p.querySelectorAll('.profile-stats b')[0].textContent=Math.round(selected.happy)+'%';p.querySelectorAll('.profile-stats b')[1].textContent=Math.round(selected.energy)+'%'}}
  function zoom(f){camera.zoom=clamp(camera.zoom*f,.55,1.8);$('zoomLabel').textContent=Math.round(camera.zoom*100)+'%';draw()}
  function center(){camera.zoom=1;camera.x=(wrap.clientWidth-WORLD.w)/2;camera.y=(wrap.clientHeight-WORLD.h)/2;$('zoomLabel').textContent='100%';draw()}
  function pointerPos(e){const r=canvas.getBoundingClientRect();return{x:e.clientX-r.left,y:e.clientY-r.top}}
  canvas.addEventListener('contextmenu',e=>e.preventDefault());canvas.addEventListener('pointerdown',e=>{const p=pointerPos(e),wp=worldPoint(p.x,p.y);const moveFighter=selectedFighter&&selectedFighter.active&&Math.hypot(selectedFighter.x-wp.x,selectedFighter.y-wp.y)<42;drag={startX:p.x,startY:p.y,cx:camera.x,cy:camera.y,moved:false,button:e.button,worldStart:wp,moveFighter};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!drag)return;const p=pointerPos(e),dx=p.x-drag.startX,dy=p.y-drag.startY;if(Math.hypot(dx,dy)>4)drag.moved=true;if(drag.moved){if(drag.moveFighter&&selectedFighter&&selectedFighter.active){selectedFighter.x=clamp(drag.worldStart.x+dx/camera.zoom,45,WORLD.w-45);selectedFighter.y=clamp(drag.worldStart.y+dy/camera.zoom,430,850)}else{camera.x=drag.cx+dx;camera.y=drag.cy+dy}draw();wrap.classList.add('dragging')}});
  canvas.addEventListener('pointerup',e=>{if(!drag)return;const p=pointerPos(e);if(!drag.moved){const wp=worldPoint(p.x,p.y);let hit=null,best=34/(camera.zoom*camera.zoom);for(let f of fighters){if(!f.active)continue;let d=Math.hypot(f.x-wp.x,f.y-25-wp.y);if(d<best){best=d;hit=f}}if(hit){selectedFighter=hit;renderFighterProfile();renderCastRoster();if(drag.button===2){hit.vy=-9;hit.vx+=hit.facing*5}else showToast('Selected '+hit.name)}else{let near=null,bd=25/(camera.zoom*camera.zoom);for(let r of residents){let d=Math.hypot(r.x-wp.x,r.y-16-wp.y);if(d<bd){bd=d;near=r}}if(near)select(near);else if(drag.button===0&&selectedFighter)fighterAttack(selectedFighter,enemyOf(selectedFighter))}}else if(selectedFighter&&selectedFighter.active){selectedFighter.x=clamp(drag.worldStart.x+(p.x-drag.startX)/camera.zoom,45,WORLD.w-45);selectedFighter.y=clamp(drag.worldStart.y+(p.y-drag.startY)/camera.zoom,430,850);selectedFighter.vx=0}drag=null;wrap.classList.remove('dragging');draw()});
  $('zoomIn').onclick=()=>zoom(1.15);$('zoomOut').onclick=()=>zoom(.87);$('centerBtn').onclick=center;
  $('pauseBtn').onclick=()=>{paused=!paused;$('pauseBtn').innerHTML=paused?'▶ <span>Resume</span>':'Ⅱ <span>Pause</span>';$('worldState').textContent=paused?'SIMULATION PAUSED':'WORLD SIMULATION'};
  $('aiMode').onchange=e=>{autoBattle=e.target.value==='battle';showToast('AI mode: '+e.target.options[e.target.selectedIndex].text)};
  $('attackBtn').onclick=()=>selectedFighter&&fighterAttack(selectedFighter,enemyOf(selectedFighter));
  $('skillBtn').onclick=()=>fighterSkill(selectedFighter);
  $('jumpBtn').onclick=()=>{if(selectedFighter){selectedFighter.vy=-10;selectedFighter.vx+=selectedFighter.facing*4}};
  $('healBtn').onclick=()=>{if(selectedFighter){selectedFighter.hp=selectedFighter.maxHp;selectedFighter.active=true;renderCastRoster();renderFighterProfile()}};
  $('addResidents').onclick=()=>{for(let i=0;i<10;i++)spawnOne();feed('✧','10 new residents arrived','Say hello to the newest neighbours.');renderResidents();showToast('10 new residents joined the valley!')};
  $('searchInput').addEventListener('input',e=>{search=e.target.value.toLowerCase().trim();renderResidents();draw()});
  $('roleFilters').addEventListener('click',e=>{const b=e.target.closest('[data-role]');if(!b)return;filter=b.dataset.role;$('roleFilters').querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));renderResidents();draw()});
  window.addEventListener('resize',resize);
  const tips=['The Outernet is a digital space full of independent stick figures.','Hollow-headed artificial figures have open, unfilled heads.','Solid-headed internet figures have filled heads matching their body color.','ViraBots are small red robotic virus creatures.','Select a named character to inspect their model and behavior.'];setInterval(()=>$('tipText').textContent=pick(tips),12000);
  seed();seedCast();renderResidents();renderFeed();resize();center();requestAnimationFrame(tick);
})();