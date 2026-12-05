(() => {
  const canvas = document.getElementById('world');
  const ctx = canvas.getContext('2d');
  const wrap = document.getElementById('canvasWrap');
  const $ = id => document.getElementById(id);
  const WORLD = {w:3200,h:2300};
  const roles = {
    builder:{label:'Builder',color:'#ff8b22',work:'building a new home',icon:'⌂'},
    gardener:{label:'Gardener',color:'#79c84a',work:'looking after the gardens',icon:'❀'},
    scholar:{label:'Scholar',color:'#48aee8',work:'reading at the library',icon:'✧'},
    artist:{label:'Artist',color:'#9b62d6',work:'making something creative',icon:'✎'},
    explorer:{label:'Explorer',color:'#f2c94c',work:'exploring the city',icon:'⌖'},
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
  // One continuous world; the zone lookup is descriptive, never a movement boundary.
  const spawnZones=[{id:0,x:0,y:0,w:WORLD.w,h:WORLD.h}];
  const camera={x:0,y:0,zoom:1};
  let selected=null,paused=false,gameTime=8*60,day=1,filter='all',search='',last=0,drag=null,toastTimer=0,feedEvents=[];
  const rand=(a,b)=>a+Math.random()*(b-a);
  const pick=a=>a[Math.floor(Math.random()*a.length)];
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  function randomName(){return pick(firstNames)+' '+pick(lastNames)}
  function zoneAt(x,y){return spawnZones.reduce((best,d)=>Math.hypot(x-(d.x+d.w/2),y-(d.y+d.h/2))<Math.hypot(x-(best.x+best.w/2),y-(best.y+best.h/2))?d:best,spawnZones[0])}
  function spawnOne(){
    const d=pick(spawnZones),role=pick(roleKeys);
    const r={id:crypto.randomUUID?crypto.randomUUID():String(Date.now()+Math.random()),name:randomName(),role,color:roles[role].color,x:rand(d.x+35,d.x+d.w-35),y:rand(d.y+35,d.y+d.h-35),vx:0,vy:0,targetX:0,targetY:0,hp:100,maxHp:100,energy:rand(55,100),happy:rand(65,99),friendship:rand(25,90),age:Math.floor(rand(18,90)),mood:pick(['Cheerful','Curious','Calm','Thoughtful','Bouncy']),activity:'wandering',timer:rand(0,4),size:rand(.82,1.16),phase:rand(0,6.28),model:Math.random()<.12?'hollow':Math.random()<.08?'pixel':'solid',zoneId:d.id,hat:false,scarf:false};
    residents.push(r);chooseTarget(r);return r;
  }
  function chooseTarget(r){
    const roll=Math.random();
    if(roll<.24){
      r.activity='socializing';
      const friends=residents.filter(x=>x!==r&&Math.hypot(x.x-r.x,x.y-r.y)<260);
      const friend=friends.length?pick(friends):null;
      r.targetX=friend?friend.x+rand(-35,35):rand(45,WORLD.w-45);
      r.targetY=friend?friend.y+rand(-35,35):rand(45,WORLD.h-45);
    }else if(roll<.48){
      r.activity='working';r.targetX=clamp(r.x+rand(-420,420),45,WORLD.w-45);r.targetY=clamp(r.y+rand(-320,320),45,WORLD.h-45);
    }else if(roll<.7){
      r.activity='relaxing';r.targetX=rand(45,WORLD.w-45);r.targetY=rand(45,WORLD.h-45);
    }else{
      r.activity='wandering';r.targetX=clamp(r.x+rand(-700,700),45,WORLD.w-45);r.targetY=clamp(r.y+rand(-520,520),45,WORLD.h-45);
    }
    r.timer=rand(5,13);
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
  const fighters=[],combatFX=[];let selectedFighter=null,autoBattle=true;let teams=[{id:0,name:'Orange',color:'#e68b4a'},{id:1,name:'Blue',color:'#559ad6'}];let nextTeamId=2;
  function createFighter(d){let [id,name,color,model,special,hp,team]=d,old=fighters.find(f=>f.id===id);if(old){old.active=true;old.hp=old.maxHp;return old}let f={id,name,color,model,special,maxHp:hp,hp,x:(team===0?520:1320)+rand(-110,110),y:620+rand(-150,150),vx:0,phase:rand(0,6),facing:1,active:true,team,targetId:null,cooldown:0,skillCooldown:rand(1,3),effect:0,stun:0,wins:0,brain:newBrain(),lastEnemyHp:null,lastSelfHp:hp};fighters.push(f);return f}
  function newBrain(){return{w1:Array.from({length:8},()=>Array.from({length:6},()=>Math.random()*.8-.4)),b1:Array.from({length:8},()=>Math.random()*.2-.1),w2:Array.from({length:3},()=>Array.from({length:8},()=>Math.random()*.7-.35)),b2:[0,0,0],last:null}}
  function nnForward(brain,features){const h=brain.w1.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*features[j],brain.b1[i])));const o=brain.w2.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*h[j],brain.b2[i])));brain.last={h,o};return o}
  function nnLearn(brain,reward){if(!brain.last)return;const {h,o}=brain.last,rate=.012*clamp(reward,-1,1);for(let i=0;i<3;i++){const grad=(1-o[i]*o[i])*rate;for(let j=0;j<8;j++)brain.w2[i][j]=clamp(brain.w2[i][j]+grad*h[j],-2,2);brain.b2[i]=clamp(brain.b2[i]+grad,-2,2)}brain.last=null}
  function seedCast(){CAST.forEach(d=>createFighter(d));selectedFighter=fighters[0];renderCastRoster()}
  function renderCastRoster(){let el=$('castRoster');const roster=[...CAST,...fighters.filter(f=>f.id.startsWith('custom_')).map(f=>[f.id,f.name,f.color])];el.innerHTML=roster.map(d=>{let f=fighters.find(x=>x.id===d[0]);return '<button class="cast-chip '+(f&&f.active?'active':'off')+' '+(selectedFighter&&selectedFighter.id===d[0]?'selected':'')+'" data-cast="'+d[0]+'"><i class="swatch" style="background:'+d[2]+'"></i>'+d[1]+'</button>'}).join('');el.querySelectorAll('[data-cast]').forEach(b=>b.onclick=()=>{let f=fighters.find(x=>x.id===b.dataset.cast);if(!f){const d=CAST.find(x=>x[0]===b.dataset.cast);if(d)f=createFighter(d)}if(f){f.active=true;f.hp=f.maxHp;selectedFighter=f;renderCastRoster();renderFighterProfile();draw()}});$('castCount').textContent=fighters.filter(f=>f.active).length+' active'}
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
    const enemies=fighters.filter(x=>x.active&&x!==f&&x.team!==f.team);
    // TDL's original fixation is The Chosen One; otherwise he picks the nearest active rival.
    if(f.id==='tdl'){const civilians=residents.filter(x=>x.hp>0).sort((a,b)=>Math.hypot(a.x-f.x,a.y-f.y)-Math.hypot(b.x-f.x,b.y-f.y));if(civilians.length&&Math.random()<.22)return civilians[0];const chosen=enemies.find(x=>x.id==='tco');if(chosen)return chosen}
    return enemies.sort((a,b)=>Math.hypot(a.x-f.x,a.y-f.y)-Math.hypot(b.x-f.x,b.y-f.y))[0];
  }
  function hitFighter(t,n,src){
    if(!t||(!residents.includes(t)&&!t.active))return;
    if(t.shieldUntil&&t.shieldUntil>performance.now())n*=.25;
    t.hp=Math.max(0,t.hp-n);t.stun=.2;t.effect=.55;t.vx+=(src.x<t.x?1:-1)*3;
    burstFX(t.x,t.y-24,t.color||'#aab5b1',1);
    if(t.hp<=0){if('active' in t)t.active=false;if(src)src.wins++;if(residents.includes(t)){feed('✦',t.name+' was defeated','The resident will recover later.');setTimeout(()=>{t.hp=t.maxHp;t.x=rand(80,WORLD.w-80);t.y=rand(550,WORLD.h-50);chooseTarget(t)},5000)}else{feed('✦',(src?src.name+' won':'Fighter disabled'),t.name+' can be summoned again.');renderCastRoster();if(selectedFighter===t){selectedFighter=src||fighters.find(x=>x.active);renderFighterProfile()}}}
  }
  function fighterAttack(f,t){
    if(!f||!f.active||!t||(!residents.includes(t)&&!t.active)||f.cooldown>0)return;
    f.facing=t.x>=f.x?1:-1;f.effect=.3;
    if(f.id==='tdl'){
      // Post-resurrection TDL uses controlled dark-energy pulses, not the generic melee swipe.
      f.cooldown=.82;tdlPulseFX(f,t);hitFighter(t,11+Math.random()*3,f);
      return;
    }
    f.cooldown=.6;slashFX(f,t);hitFighter(t,9+Math.random()*4,f);
  }
  function runCustomSkill(f){
    const pack=f.customPack,skill=pack&&pack.skill;if(!skill)return false;
    const target=enemyOf(f);const actions=Array.isArray(skill.actions)?skill.actions:[];
    f.skillCooldown=Math.max(.5,Number(skill.cooldown)||5);f.effect=.9;
    for(const action of actions){
      const amount=clamp(Number(action.amount)||0,0,1000);
      if(action.type==='damage_target'&&target){hitFighter(target,amount||10,f);burstFX(target.x,target.y-24,action.color||f.color,1)}
      else if(action.type==='heal_self'){f.hp=Math.min(f.maxHp,f.hp+(amount||10));burstFX(f.x,f.y-24,action.color||'#9ce6a3',.8)}
      else if(action.type==='heal_team'){fighters.filter(x=>x.active&&x.team===f.team&&x!==f).forEach(x=>{x.hp=Math.min(x.maxHp,x.hp+(amount||10));burstFX(x.x,x.y-24,action.color||'#9ce6a3',.55)})}
      else if(action.type==='dash_to_target'&&target){const dx=target.x-f.x,dy=target.y-f.y,d=Math.hypot(dx,dy)||1;f.x=clamp(target.x-dx/d*55,45,WORLD.w-45);f.y=clamp(target.y-dy/d*55,45,WORLD.h-45);f.facing=dx>=0?1:-1;burstFX(f.x,f.y-24,action.color||f.color,.8)}
      else if(action.type==='area_damage'){fighters.filter(x=>x.active&&x!==f&&x.team!==f.team&&Math.hypot(x.x-f.x,x.y-f.y)<(Number(action.radius)||130)).forEach(x=>hitFighter(x,amount||8,f));burstFX(f.x,f.y-24,action.color||f.color,1.6)}
      else if(action.type==='shield'){f.shieldUntil=performance.now()+Math.min(10000,amount||2500);f.effect=1.2;burstFX(f.x,f.y-24,action.color||'#8fc9ff',1.3)}
    }
    showToast(f.name+' used '+(skill.name||'a custom ability'));renderFighterProfile();return true;
  }
  function fighterSkill(f){
    if(!f||!f.active||(!f.special&&f.id!=='mitsi')||f.skillCooldown>0){showToast('Special is not ready');return}
    if(f.customPack){runCustomSkill(f);return}
    if(f.id==='mitsi'){f.skillCooldown=6;f.effect=1.1;burstFX(f.x,f.y-26,'#f2e9d2',1.4);const allies=[...fighters.filter(x=>x.active&&x.team===f.team&&x!==f),...residents.filter(x=>x.hp<x.maxHp)];allies.forEach(x=>{x.hp=Math.min(x.maxHp,x.hp+x.maxHp*.22);burstFX(x.x,x.y-24,'#9ce6a3',.4)});showToast('Mitsi healed her friends');renderFighterProfile();return}
    let t=enemyOf(f);
    if(f.id==='tdl'){
      // His fused virus form liquefies, relocates, then releases a contained dark-energy pulse.
      f.skillCooldown=7.2;f.effect=1.25;
      if(t){
        const side=t.x>=f.x?-1:1;
        tdlVanishFX(f.x,f.y-24);
        f.x=clamp(t.x+side*72,45,WORLD.w-45);
        f.y=clamp(t.y+rand(-24,24),430,850);
        f.facing=t.x>=f.x?1:-1;
        tdlPulseFX(f,t,true);
        hitFighter(t,19,f);
      }else{tdlVanishFX(f.x,f.y-24)}
      showToast('The Dark Lord: VIRAL RELOCATION');
      renderFighterProfile();return;
    }
    f.skillCooldown=5;f.effect=1.1;burstFX(f.x,f.y-26,f.color,1.7);
    if(t){burstFX(t.x,t.y-24,'#f5d36b',1.7);hitFighter(t,f.id==='tsc'?23:16,f)}
    if(f.id==='blue')f.hp=Math.min(f.maxHp,f.hp+20);
    if(f.id==='green')fighters.filter(x=>x.active&&x.team===f.team).forEach(x=>x.hp=Math.min(x.maxHp,x.hp+12));
    if(f.id==='purple'){f.vx+=f.facing*12;f.vy=-9}
    showToast(f.name+' used a special ability');renderFighterProfile();
  }
  function tdlPulseFX(a,b,large=false){
    combatFX.push({kind:'tdlPulse',x1:a.x,y1:a.y-24,x2:b.x,y2:b.y-24,age:0,duration:large?.48:.3,large});
    burstFX(b.x,b.y-24,'#e51b28',large?1.25:.8);
  }
  function tdlVanishFX(x,y){
    combatFX.push({kind:'tdlVanish',x,y,age:0,duration:.42});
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
      }else if(fx.kind==='tdlPulse'){
        ctx.lineCap='round';ctx.strokeStyle='#a90016';ctx.lineWidth=fx.large?12:8;ctx.beginPath();ctx.moveTo(fx.x1,fx.y1);ctx.quadraticCurveTo((fx.x1+fx.x2)/2,Math.min(fx.y1,fx.y2)-24,fx.x2,fx.y2);ctx.stroke();
        ctx.strokeStyle='#ff303d';ctx.lineWidth=fx.large?5:3;ctx.beginPath();ctx.moveTo(fx.x1,fx.y1);ctx.quadraticCurveTo((fx.x1+fx.x2)/2,Math.min(fx.y1,fx.y2)-24,fx.x2,fx.y2);ctx.stroke();
        ctx.strokeStyle='#ffb1b6';ctx.lineWidth=1.2;ctx.beginPath();ctx.moveTo(fx.x1,fx.y1);ctx.lineTo(fx.x2,fx.y2);ctx.stroke();
      }else if(fx.kind==='tdlVanish'){
        ctx.translate(fx.x,fx.y);ctx.rotate(p*Math.PI*1.5);ctx.strokeStyle='#b20b20';ctx.lineWidth=4*(1-p)+1;
        for(let j=0;j<3;j++){ctx.beginPath();ctx.ellipse(0,0,7+j*5,18+j*4,p*.8+j,0,Math.PI*2);ctx.stroke()}
        ctx.fillStyle='#15151a';ctx.globalAlpha=fade*.65;ctx.beginPath();ctx.arc(0,0,12*(1-p),0,Math.PI*2);ctx.fill();
      }
      ctx.restore();
    }
  }
  function drawFighter(f){
    if(!f.active)return;
    ctx.save();
    ctx.translate(f.x,f.y+Math.sin(f.phase*2)*1.2);
    // Facing mirrors horizontally only; character height and width share one stature scale.
    ctx.scale(f.facing<0?-1:1,1);
    const stature=f.id==='ballista'?.78:(['tco','tdl','victim','agent','primal'].includes(f.id)?1.08:1);
    ctx.scale(stature,stature);
    const bob=Math.sin(f.phase*3)*1.3,walk=Math.sin(f.phase*2.3)*4.5;
    const ink=f.color;
    const line=f.model==='pixel'?4:f.model==='rough'?4.4:3.2;
    if(selectedFighter===f){ctx.strokeStyle='#e8c86a';ctx.lineWidth=1.8;ctx.setLineDash([4,3]);ctx.beginPath();ctx.ellipse(0,-23,17,36,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])}
    if(f.effect>0){ctx.strokeStyle=f.color;ctx.globalAlpha=.65;ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(0,-25,18+(1-f.effect)*15,0,Math.PI*2);ctx.stroke();ctx.globalAlpha=1}
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=ink;ctx.lineWidth=line;
    if(f.model==='pixel')ctx.scale(.78,.78);else if(f.model==='rough')ctx.scale(1.08,1.08);
    if(f.customPack&&f.customPack.rig&&f.customPack.rig.parts&&Object.values(f.customPack.rig.parts).some(p=>p&&p.dataUrl)){
      const anchors={head:[0,-17.4],torso:[0,-4.2],upperArmL:[-5,-9],forearmL:[-8.2,-2.6],upperArmR:[5,-9],forearmR:[8.2,-2.6],thighL:[-2.8,5.8],lowerLegL:[-3.6,13.4],thighR:[2.8,5.8],lowerLegR:[3.6,13.4],extra:[0,0]};
      for(const [key,p] of Object.entries(f.customPack.rig.parts)){
        if(!p||!p.dataUrl)continue;
        f._spriteCache=f._spriteCache||{};
        let sprite=f._spriteCache[key];
        if(!sprite){sprite=new Image();sprite.src=p.dataUrl;f._spriteCache[key]=sprite}
        if(!sprite.complete||!sprite.naturalWidth)continue;
        const anchor=anchors[key]||[0,0];ctx.save();ctx.translate(anchor[0]+(Number(p.x)||0)*.12,anchor[1]+(Number(p.y)||0)*.12);ctx.rotate((Number(p.rotation)||0)*Math.PI/180);const scale=(Number(p.scale)||100)/100;ctx.scale(scale,scale);ctx.drawImage(sprite,-30,-30,60,60);ctx.restore();
      }
    }else if(f.customRig){
      const partAnchors={head:[0,-39],torso:[0,-17],upperArmL:[-9,-23],forearmL:[-15,-10],upperArmR:[9,-23],forearmR:[15,-10],thighL:[-5,-9],lowerLegL:[-9,0],thighR:[5,-9],lowerLegR:[9,0]};
      for(const [key,p] of Object.entries(f.customRig.parts)){const anchor=partAnchors[key]||[0,0];ctx.save();ctx.translate(anchor[0]+p.x*.12,anchor[1]+p.y*.12);ctx.rotate(p.rotation*Math.PI/180);ctx.scale(p.scale*.12,p.scale*.12);ctx.lineWidth=3.2/.12;ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=ink;for(const path of p.paths){if(path.length<2)continue;ctx.beginPath();path.forEach((pt,i)=>i?ctx.lineTo(pt.x-120,pt.y-100):ctx.moveTo(pt.x-120,pt.y-100));ctx.stroke()}ctx.restore()}
    }else if(f.model==='pixel'){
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
      // Draw exactly one circular outline for every hollow head.
      const headRadius=(f.id==='tsc'||f.id==='tco')?8.2:(f.id==='tdl'?7.2:7.7);
      ctx.arc(0,headY,headRadius,0,Math.PI*2);
      ctx.stroke();
    }else if(f.model==='agent'){
      ctx.fillStyle='#f5f5f2';ctx.strokeStyle=f.color;ctx.lineWidth=1.8;ctx.beginPath();ctx.arc(0,headY,7.2,0,Math.PI*2);ctx.fill();ctx.stroke();
    }else if(f.model==='pixel'){
      ctx.fillStyle=f.color;ctx.fillRect(-6,headY-6,12,12);ctx.strokeStyle='#242424';ctx.lineWidth=1.5;ctx.strokeRect(-6,headY-6,12,12);
    }else{
      ctx.fillStyle=f.color;ctx.strokeStyle=f.color;ctx.lineWidth=1.4;ctx.beginPath();ctx.arc(0,headY,headR,0,Math.PI*2);ctx.fill();ctx.stroke();
    }
    if(f.id==='tdl'){
      ctx.fillStyle='#151515';ctx.beginPath();ctx.arc(-9,-15,2.4,0,Math.PI*2);ctx.arc(9,-15,2.4,0,Math.PI*2);ctx.fill();
      ctx.strokeStyle='#151515';ctx.lineWidth=2.3;ctx.beginPath();ctx.moveTo(-8,-17);ctx.lineTo(-10,-13);ctx.moveTo(8,-17);ctx.lineTo(10,-13);ctx.stroke();
      // His fused wristbands leave his hands permanently dark in the later-era design.
      ctx.fillStyle='#111116';ctx.beginPath();ctx.arc(-9,-15,3.2,0,Math.PI*2);ctx.arc(9,-15,3.2,0,Math.PI*2);ctx.fill();
      if(f.effect>0){ctx.globalAlpha=.55;ctx.strokeStyle='#d20c25';ctx.lineWidth=2;ctx.beginPath();ctx.arc(0,-24,15+Math.sin(f.phase*8)*3,0,Math.PI*2);ctx.stroke();ctx.globalAlpha=1}
    }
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
  function updateFighters(dt){for(let f of fighters){if(!f.active)continue;if(f.id==='mitsi'||f.id==='corn_dog'){f.phase+=dt*5;f.cooldown=Math.max(0,f.cooldown-dt);f.skillCooldown=Math.max(0,f.skillCooldown-dt);f.effect=Math.max(0,f.effect-dt);continue}f.phase+=dt*5;f.cooldown=Math.max(0,f.cooldown-dt);f.skillCooldown=Math.max(0,f.skillCooldown-dt);f.effect=Math.max(0,f.effect-dt);f.stun=Math.max(0,f.stun-dt);if(Math.abs(f.vy)>.01){f.y+=f.vy*dt;f.vy+=34*dt;if(f.y>610){f.y=610;f.vy=0}}if(!autoBattle||f.stun>0){f.x=clamp(f.x+f.vx*dt*22,45,WORLD.w-45);f.vx*=.88;continue}let t=enemyOf(f);if(!t)continue;let dx=t.x-f.x,dy=t.y-f.y,dist=Math.hypot(dx,dy)||1;f.facing=dx>=0?1:-1;if(f.lastEnemyHp!==null)nnLearn(f.brain,((f.lastEnemyHp-t.hp)-(f.lastSelfHp-f.hp)*1.2)/Math.max(1,f.maxHp));f.lastEnemyHp=t.hp;f.lastSelfHp=f.hp;let out=nnForward(f.brain,[clamp(dx/260,-1,1),clamp(dy/160,-1,1),f.hp/f.maxHp*2-1,t.hp/t.maxHp*2-1,clamp(f.cooldown/1.5,0,1),0]);if(f.customPack){const cfg=f.customPack.behavior||{},desired=clamp(Number(cfg.preferredRange)||85,35,300);if(dist>desired+18){const speed=clamp(Number(cfg.moveSpeed)||40,5,160);f.vx+=(dx/dist*speed-f.vx)*Math.min(1,dt*2.5);f.x+=f.vx*dt;f.y+=clamp(dy/dist*speed*dt,-14,14)}else if(f.cooldown<=0&&dist<clamp(Number(cfg.attackRange)||48,20,180)){fighterAttack(f,t)}if(f.skillCooldown<=0&&dist<clamp(Number(cfg.skillRange)||180,30,400))fighterSkill(f)}else if(f.id==='tdl'){const desired=105;if(dist>desired+24){let speed=47+Math.max(0,out[1])*24;f.vx+=(dx/dist*speed-f.vx)*Math.min(1,dt*3);f.x+=f.vx*dt;f.y+=clamp(dy/dist*speed*dt,-15,15)}else if(dist<desired-24){f.vx-=dx/dist*24*dt;f.x+=f.vx*dt;f.y-=dy/dist*14*dt}else{f.x+=Math.cos(f.phase*1.7)*17*dt;f.y+=Math.sin(f.phase*1.7)*12*dt}if(f.cooldown<=0&&dist<205&&out[0]>-.65)fighterAttack(f,t);if(f.skillCooldown<=0&&dist<245&&out[2]>-.55)fighterSkill(f)}else{if(dist>44){let speed=31+Math.max(0,out[1])*27;f.vx+=(dx/dist*speed-f.vx)*Math.min(1,dt*2.4);f.x+=f.vx*dt;f.y+=clamp(dy/dist*speed*dt,-12,12)}else if(f.cooldown<=0&&out[0]>-.45)fighterAttack(f,t);if(f.special&&f.skillCooldown<=0&&dist<165&&out[2]>-.25)fighterSkill(f)}f.x=clamp(f.x,45,WORLD.w-45);f.y=clamp(f.y,45,WORLD.h-45)}updateCombatFX(dt)}

  function renderTeams(){const el=$('teamList');if(!el)return;el.innerHTML=teams.map(t=>'<div class="team-row"><input data-team-name="'+t.id+'" value="'+t.name.replace(/"/g,'&quot;')+'" maxlength="24"><input type="color" data-team-color="'+t.id+'" value="'+t.color+'"><button data-team-delete="'+t.id+'" '+(teams.length<2?'disabled':'')+'>Delete</button><button data-team-assign="'+t.id+'">Assign</button></div>').join('');el.querySelectorAll('[data-team-name]').forEach(x=>x.onchange=()=>{const t=teams.find(t=>t.id===+x.dataset.teamName);if(t)t.name=x.value.trim()||'Team'});el.querySelectorAll('[data-team-color]').forEach(x=>x.oninput=()=>{const t=teams.find(t=>t.id===+x.dataset.teamColor);if(t){t.color=x.value;fighters.filter(f=>f.team===t.id&&f.id.startsWith('custom_')).forEach(f=>f.color=t.color)}});el.querySelectorAll('[data-team-delete]').forEach(x=>x.onclick=()=>{if(teams.length<2)return;const id=+x.dataset.teamDelete,other=teams.find(t=>t.id!==id);fighters.filter(f=>f.team===id).forEach(f=>f.team=other.id);teams=teams.filter(t=>t.id!==id);renderTeams();renderFighterProfile();renderCastRoster()});el.querySelectorAll('[data-team-assign]').forEach(x=>x.onclick=()=>{if(selectedFighter){selectedFighter.team=+x.dataset.teamAssign;renderFighterProfile();renderCastRoster()}})}
  function seed(){for(let i=0;i<320;i++)spawnOne();feed('⌂','The city is thriving','Victim and Mitsi’s company has grown into a major part of city life.');feed('⚙','Repairs and deliveries','Workers are moving between workshops, offices and homes.');}
  function feed(icon,title,detail){feedEvents.unshift({icon,title,detail,time:Math.floor(gameTime/60)+':'+String(Math.floor(gameTime%60)).padStart(2,'0')});feedEvents=feedEvents.slice(0,5);renderFeed()}
  function renderFeed(){$('activityFeed').innerHTML=feedEvents.map(e=>'<div class="activity-item"><span class="activity-icon">'+e.icon+'</span><div><b>'+e.title+'</b><br>'+e.detail+'<small>Day '+day+' · '+e.time+'</small></div></div>').join('')}
  function showToast(s){const el=$('toast');el.textContent=s;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),1900)}
  function resize(){
    const rect=wrap.getBoundingClientRect();
    if(!rect.width||!rect.height)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    // Keep the CSS size and backing bitmap in the same aspect ratio.
    // Independent rounded backing dimensions avoid browser resampling distortion.
    const pixelWidth=Math.max(1,Math.round(rect.width*dpr));
    const pixelHeight=Math.max(1,Math.round(rect.height*dpr));
    canvas.style.width=rect.width+'px';
    canvas.style.height=rect.height+'px';
    if(canvas.width!==pixelWidth)canvas.width=pixelWidth;
    if(canvas.height!==pixelHeight)canvas.height=pixelHeight;
    const scaleX=canvas.width/rect.width;
    const scaleY=canvas.height/rect.height;
    ctx.setTransform(scaleX,0,0,scaleY,0,0);
    draw();
  }
  function worldPoint(sx,sy){return{x:(sx-camera.x)/camera.zoom,y:(sy-camera.y)/camera.zoom}}
  function screenPoint(x,y){return{x:x*camera.zoom+camera.x,y:y*camera.zoom+camera.y}}
  function roundRect(x,y,w,h,r,fill,stroke){ctx.beginPath();ctx.roundRect(x,y,w,h,r);if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=2;ctx.stroke()}}
  function ellipse(x,y,rx,ry,color){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);ctx.fillStyle=color;ctx.fill()}
  function drawTree(x,y,s=1){ctx.save();ctx.translate(x,y);ctx.scale(s,s);ellipse(0,13,13,5,'#6d8058');roundRect(-3,-7,6,22,2,'#80694a');ellipse(0,-17,16,19,'#527b55');ellipse(-9,-23,9,11,'#689463');ellipse(8,-25,10,12,'#719e69');ctx.restore()}
  function drawHouse(x,y,w=76,h=62,color='#e9d0a0'){ctx.fillStyle='#94765b';ctx.fillRect(x-w/2,y-h/2+12,w,h-12);ctx.beginPath();ctx.moveTo(x-w/2-8,y-h/2+14);ctx.lineTo(x,y-h/2-20);ctx.lineTo(x+w/2+8,y-h/2+14);ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.fillStyle='#52665a';ctx.fillRect(x-8,y+4,16,26);ctx.fillStyle='#a8c4b0';ctx.fillRect(x-29,y-5,12,13);ctx.fillRect(x+17,y-5,12,13)}
  function drawBuilding(x,y,w,h,base,seed=0){
    ctx.fillStyle=base;ctx.fillRect(x,y,w,h);ctx.fillStyle='rgba(255,255,255,.16)';ctx.fillRect(x,y,w,6);
    const cols=Math.max(2,Math.floor((w-18)/22)),rows=Math.max(2,Math.floor((h-22)/25));
    for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){ctx.fillStyle=((r*7+c*11+seed)%8)<5?'#f1d99d':'#304455';ctx.fillRect(x+9+c*22,y+13+r*25,10,13)}
    ctx.fillStyle='rgba(16,27,40,.45)';ctx.fillRect(x+4,y+h-10,w-8,10);
  }
  function drawCity(){
    // Natural ground fills the expanded map; the original city remains intact in its original coordinates.
    const ground=ctx.createLinearGradient(0,0,WORLD.w,WORLD.h);ground.addColorStop(0,'#c4d1c2');ground.addColorStop(.45,'#a9c49c');ground.addColorStop(1,'#d0c99f');ctx.fillStyle=ground;ctx.fillRect(0,0,WORLD.w,WORLD.h);
    for(let i=0;i<30;i++){const x=i*68-10,h=110+(i*71)%230;ctx.fillStyle=i%3?'#758b99':'#637c8c';ctx.fillRect(x,490-h,54,h)}
    // The street grid stops at the edge of the existing city instead of covering the countryside.
    ctx.fillStyle='#69757d';ctx.fillRect(0,520,1900,800);ctx.fillStyle='#4b5963';
    for(let x=0;x<1900;x+=380)ctx.fillRect(x+140,520,74,800);
    for(let y=670;y<1320;y+=310)ctx.fillRect(0,y,1900,70);
    ctx.strokeStyle='rgba(240,229,190,.8)';ctx.lineWidth=3;ctx.setLineDash([18,18]);
    for(let x=0;x<1900;x+=380){ctx.beginPath();ctx.moveTo(x+177,520);ctx.lineTo(x+177,1320);ctx.stroke()}
    for(let y=705;y<1320;y+=310){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(1900,y);ctx.stroke()}ctx.setLineDash([]);
    for(let row=0;row<3;row++)for(let col=0;col<5;col++){
      const x=18+col*380,y=545+row*310,colors=['#aeb9bd','#c1b5a5','#9cabb2','#b9aaa0','#a4b5b8'];
      drawBuilding(x,y,105,95+(row%2)*24,colors[(col+row)%5],col+row*5);
      drawBuilding(x+225,y+8,112,105+(col%2)*20,colors[(col+row+2)%5],col+row*9+3);
    }
    ctx.fillStyle='#8fae89';ctx.fillRect(760,680,285,74);ctx.fillStyle='#d6d0bd';ctx.fillRect(777,695,251,44);
    for(let i=0;i<7;i++){const x=792+i*36;ctx.fillStyle='#476e50';ctx.beginPath();ctx.arc(x,674,12,0,Math.PI*2);ctx.fill();ctx.fillStyle='#80664b';ctx.fillRect(x-2,681,4,9)}
    // Rocket Corp headquarters is established; no invented city or district names are shown.
    ctx.save();ctx.shadowColor='rgba(32,73,105,.35)';ctx.shadowBlur=22;ctx.fillStyle='#dce4e7';ctx.beginPath();ctx.moveTo(1100,520);ctx.lineTo(1142,375);ctx.lineTo(1335,375);ctx.lineTo(1375,520);ctx.closePath();ctx.fill();ctx.restore();
    ctx.fillStyle='#7895a8';ctx.fillRect(1120,520,235,220);ctx.fillStyle='#203d59';ctx.fillRect(1142,545,191,170);
    for(let r=0;r<5;r++)for(let c=0;c<4;c++){ctx.fillStyle=(r+c)%3?'#8bc3dc':'#f5d68c';ctx.fillRect(1155+c*42,558+r*29,24,16)}
    ctx.fillStyle='#e7edf0';ctx.fillRect(1208,414,62,104);ctx.fillStyle='#315b7b';ctx.beginPath();ctx.moveTo(1239,423);ctx.lineTo(1224,464);ctx.lineTo(1239,457);ctx.lineTo(1254,464);ctx.closePath();ctx.fill();
    ctx.fillStyle='#9babb2';ctx.fillRect(1400,560,220,150);ctx.fillStyle='#354c5c';ctx.fillRect(1414,580,192,110);
    for(let i=0;i<3;i++){ctx.fillStyle='#c8d7dc';ctx.fillRect(1425+i*58,594,45,80)}
    for(let y=650;y<1240;y+=160)for(let x=105;x<1800;x+=380){ctx.fillStyle='#4a5660';ctx.fillRect(x,y,4,28);ctx.fillStyle='#f5e6b4';ctx.beginPath();ctx.arc(x+2,y,5,0,Math.PI*2);ctx.fill()}
    for(let i=0;i<12;i++){const x=25+(i*157)%1800,y=635+(i*97)%620;ctx.fillStyle=['#b84e48','#e0d5b6','#4b718d'][i%3];roundRect(x,y,24,12,3,ctx.fillStyle);ctx.fillStyle='#283745';ctx.fillRect(x+4,y+9,5,4);ctx.fillRect(x+16,y+9,5,4)}
  }
  function drawOutskirts(){
    // East: low hills, a lake, a riverside road and scattered suburbs.
    // Organic terrain transition instead of a rectangular region boundary.
    ctx.fillStyle='#a9c68f';ctx.beginPath();ctx.moveTo(1780,0);ctx.bezierCurveTo(2140,90,1980,340,2180,520);ctx.bezierCurveTo(2360,720,2080,920,2250,1320);ctx.lineTo(3200,1320);ctx.lineTo(3200,0);ctx.closePath();ctx.fill();
    ctx.fillStyle='#b9cb9a';ctx.beginPath();ctx.moveTo(1900,0);ctx.quadraticCurveTo(2260,180,2130,430);ctx.quadraticCurveTo(2050,620,1900,690);ctx.closePath();ctx.fill();
    ctx.fillStyle='#8eaf83';ctx.beginPath();ctx.moveTo(2780,0);ctx.quadraticCurveTo(3150,210,3200,510);ctx.lineTo(3200,0);ctx.closePath();ctx.fill();
    // Lake and its sandy shore.
    ctx.fillStyle='#d9c99b';ctx.beginPath();ctx.ellipse(2600,310,360,205,-.12,0,Math.PI*2);ctx.fill();
    const lake=ctx.createLinearGradient(2300,160,2860,470);lake.addColorStop(0,'#80b9c7');lake.addColorStop(1,'#4e91aa');
    ctx.fillStyle=lake;ctx.beginPath();ctx.ellipse(2600,300,333,177,-.12,0,Math.PI*2);ctx.fill();
    ctx.strokeStyle='rgba(238,249,238,.5)';ctx.lineWidth=4;
    for(let i=0;i<5;i++){ctx.beginPath();ctx.ellipse(2580+i*10,285+i*5,190-i*18,70-i*7,-.12,0,Math.PI);ctx.stroke()}
    // A curving highway links the city to the outskirts.
    ctx.lineCap='round';ctx.strokeStyle='#6c7472';ctx.lineWidth=62;ctx.beginPath();ctx.moveTo(1830,900);ctx.bezierCurveTo(2050,880,1980,700,2180,650);ctx.bezierCurveTo(2400,600,2750,760,3200,680);ctx.stroke();
    ctx.strokeStyle='#d8d0ad';ctx.lineWidth=3;ctx.setLineDash([22,20]);ctx.beginPath();ctx.moveTo(1830,900);ctx.bezierCurveTo(2050,880,1980,700,2180,650);ctx.bezierCurveTo(2400,600,2750,760,3200,680);ctx.stroke();ctx.setLineDash([]);
    // Small houses and tree-lined lanes beyond the dense city blocks.
    for(let i=0;i<16;i++){const x=2010+(i%4)*285+(Math.floor(i/4)%2)*45,y=780+Math.floor(i/4)*115;drawHouse(x,y,58,48,['#e9d0a0','#d8bba0','#c7d3c5','#d8d0ad'][i%4]);drawTree(x-42,y+28,.68);drawTree(x+48,y+30,.72)}
    // Northern woodland.
    for(let i=0;i<36;i++){const x=2020+(i*173)%1160,y=35+(i*97)%115;drawTree(x,y,.65+(i%4)*.12)}
    // South: farmland, orchards, a winding river and a small rural settlement.
    // Fields blend into the shared landscape along an irregular natural edge.
    ctx.fillStyle='#b5c88e';ctx.beginPath();ctx.moveTo(0,1270);ctx.bezierCurveTo(420,1340,610,1250,980,1335);ctx.bezierCurveTo(1300,1410,1530,1260,1900,1340);ctx.bezierCurveTo(2250,1420,2650,1270,3200,1360);ctx.lineTo(3200,2300);ctx.lineTo(0,2300);ctx.closePath();ctx.fill();
    for(let row=0;row<7;row++)for(let col=0;col<8;col++){
      const x=35+col*225,y=1370+row*125;
      ctx.fillStyle=(row+col)%3===0?'#d2c58d':(row+col)%3===1?'#a5bd7d':'#c2c98b';
      ctx.fillRect(x,y,185,92);
      ctx.strokeStyle='rgba(94,119,69,.34)';ctx.lineWidth=2;
      for(let n=0;n<7;n++){ctx.beginPath();ctx.moveTo(x+10+n*25,y+8);ctx.lineTo(x+10+n*25,y+84);ctx.stroke()}
    }
    // River meanders through the southern countryside.
    ctx.lineCap='round';ctx.strokeStyle='#d9d0a8';ctx.lineWidth=76;ctx.beginPath();ctx.moveTo(0,1810);ctx.bezierCurveTo(350,1690,450,2020,830,1900);ctx.bezierCurveTo(1120,1810,1200,1570,1500,1690);ctx.bezierCurveTo(1680,1760,1740,2050,1960,2140);ctx.stroke();
    ctx.strokeStyle='#70aebe';ctx.lineWidth=57;ctx.beginPath();ctx.moveTo(0,1810);ctx.bezierCurveTo(350,1690,450,2020,830,1900);ctx.bezierCurveTo(1120,1810,1200,1570,1500,1690);ctx.bezierCurveTo(1680,1760,1740,2050,1960,2140);ctx.stroke();
    // Rural roads and a bridge.
    ctx.strokeStyle='#777b70';ctx.lineWidth=25;ctx.beginPath();ctx.moveTo(250,1320);ctx.bezierCurveTo(350,1500,90,1650,300,1880);ctx.bezierCurveTo(500,2080,820,2120,1050,2300);ctx.stroke();
    ctx.strokeStyle='#d4cba9';ctx.lineWidth=2;ctx.setLineDash([13,13]);ctx.beginPath();ctx.moveTo(250,1320);ctx.bezierCurveTo(350,1500,90,1650,300,1880);ctx.bezierCurveTo(500,2080,820,2120,1050,2300);ctx.stroke();ctx.setLineDash([]);
    ctx.fillStyle='#8b8d82';ctx.fillRect(730,1858,120,28);ctx.fillStyle='#c6bda1';ctx.fillRect(738,1864,104,7);
    // Orchards and a few barns/houses.
    for(let row=0;row<4;row++)for(let col=0;col<6;col++)drawTree(2130+col*145,1450+row*145,.78);
    for(let i=0;i<8;i++){const x=260+(i%4)*370,y=1510+Math.floor(i/4)*470;drawHouse(x,y,70,58,i%2?'#d8bba0':'#e9d0a0');ctx.fillStyle='#a45d45';ctx.fillRect(x-20,y-42,40,24);ctx.fillStyle='#e4e0cc';ctx.fillRect(x-12,y-35,24,17)}
    // Low hills and rocky ridges at the far edge.
    ctx.fillStyle='#91ad80';ctx.beginPath();ctx.moveTo(2300,2300);ctx.quadraticCurveTo(2550,1960,2780,2110);ctx.quadraticCurveTo(3000,1900,3200,2050);ctx.lineTo(3200,2300);ctx.closePath();ctx.fill();
    for(let i=0;i<18;i++){const x=2350+i*47,y=2150+(i%4)*24;ctx.fillStyle='#788d78';ctx.beginPath();ctx.ellipse(x,y,25,10,-.25,0,Math.PI*2);ctx.fill()}
  }
  function drawWorld(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    ctx.clearRect(0,0,w,h);ctx.save();ctx.translate(camera.x,camera.y);ctx.scale(camera.zoom,camera.zoom);drawCity();drawOutskirts();
    for(const r of residents){if(filter!=='all'&&r.model!==filter)continue;if(search&&!r.name.toLowerCase().includes(search))continue;drawStick(r)}
    for(const f of fighters)drawFighter(f);
    if(selectedFighter&&selectedFighter.active){const target=enemyOf(selectedFighter);if(target){ctx.save();ctx.strokeStyle=selectedFighter.color;ctx.globalAlpha=.72;ctx.lineWidth=2;ctx.setLineDash([7,6]);ctx.beginPath();ctx.moveTo(selectedFighter.x,selectedFighter.y-22);ctx.lineTo(target.x,target.y-22);ctx.stroke();ctx.setLineDash([]);ctx.fillStyle='#26384c';ctx.font='600 10px DM Sans';ctx.fillText('TARGET: '+target.name,(selectedFighter.x+target.x)/2,(selectedFighter.y+target.y)/2-34);ctx.restore()}}
    drawCombatFX();ctx.restore();
  }
  function drawStick(r){
    ctx.save();
    // Residents only use uniform scaling: never stretch a stick figure to fit the canvas.
    const figureScale=clamp(Number.isFinite(r.size)?r.size:1,.82,1.16);
    ctx.translate(r.x,r.y+Math.sin(r.phase)*1.2);ctx.scale(figureScale,figureScale);
    const bob=Math.sin(r.phase*2)*1.1,leg=Math.sin(r.phase*1.8)*3.5,arm=Math.cos(r.phase*1.8)*2.5;
    if(selected===r){ctx.strokeStyle='#d8a64c';ctx.lineWidth=1.6;ctx.setLineDash([3,3]);ctx.beginPath();ctx.ellipse(0,-15,13,22,0,0,Math.PI*2);ctx.stroke();ctx.setLineDash([])}
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=r.color;ctx.lineWidth=2.8;
    ctx.beginPath();ctx.moveTo(0,-23+bob);ctx.lineTo(0,-8);ctx.moveTo(0,-19+bob);ctx.lineTo(-8,-11+arm);ctx.moveTo(0,-19+bob);ctx.lineTo(8,-11-arm);ctx.moveTo(0,-8);ctx.lineTo(-5+leg,-1);ctx.moveTo(0,-8);ctx.lineTo(5-leg,-1);ctx.stroke();
    ctx.fillStyle=r.color;ctx.strokeStyle=r.color;ctx.lineWidth=1.6;ctx.beginPath();ctx.arc(0,-29+bob,6.7,0,Math.PI*2);ctx.fill();ctx.stroke();
    if(r.model==='hollow'){ctx.fillStyle='#f2f3ee';ctx.strokeStyle=r.color;ctx.lineWidth=2.4;ctx.beginPath();ctx.ellipse(0,-29+bob,6.5,7,-.05,0,Math.PI*2);ctx.fill();ctx.stroke();ctx.globalCompositeOperation='destination-out';ctx.beginPath();ctx.ellipse(.1,-29+bob,3.8,4.3,0,0,Math.PI*2);ctx.fill();ctx.globalCompositeOperation='source-over'}
    if(r.model==='pixel'){ctx.fillStyle=r.color;ctx.fillRect(-5,-34+bob,10,10)}
    if(selected===r){ctx.fillStyle='#24313b';ctx.font='600 8px DM Sans';ctx.textAlign='center';ctx.fillText(r.name.split(' ')[0],0,-43)}
    ctx.restore();
  }
  function draw(){drawWorld()}
  function update(dt){
    if(paused)return;
    gameTime+=dt*5.5;if(gameTime>=1440){gameTime-=1440;day++;feed('🌅','A new morning','The city wakes up for another day.')}
    updateFighters(dt);
    for(const r of residents){
      r.phase+=dt*5;r.timer-=dt;r.zoneId=zoneAt(r.x,r.y).id;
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
    if(Math.random()<dt*.04){const r=pick(residents);feed(pick(['☀','✿','♫','⌂','✧']),r.name+' is '+pick(['making a new friend','taking a little break','sharing a good idea','exploring somewhere new']),'City resident')}
  }
  function updateHud(){
    $('population').textContent=residents.length;$('happiness').textContent=Math.round(residents.reduce((a,r)=>a+r.happy,0)/residents.length)+'%';
    $('clock').textContent='Day '+day+' · '+String(Math.floor(gameTime/60)).padStart(2,'0')+':'+String(Math.floor(gameTime%60)).padStart(2,'0');
    $('visibleCount').textContent=filtered().length+' residents';
  }
  function filtered(){return residents.filter(r=>(filter==='all'||r.model===filter)&&(!search||r.name.toLowerCase().includes(search)))}
  function renderResidents(){
    const arr=filtered().slice().sort((a,b)=>a.name.localeCompare(b.name)).slice(0,45);
    $('residentList').innerHTML=arr.map(r=>'<button class="resident-row '+(selected===r?'selected':'')+'" data-id="'+r.id+'"><span class="mini-avatar" style="background:'+r.color+'">'+r.name[0]+'</span><span class="resident-meta"><strong>'+r.name+'</strong><small>'+'City resident'+'</small></span><span class="resident-mood">'+(r.happy>85?'✦':r.happy>65?'☺':'◌')+'</span></button>').join('');
    $('residentList').querySelectorAll('[data-id]').forEach(el=>el.addEventListener('click',()=>select(residents.find(r=>r.id===el.dataset.id))));
    updateHud();
  }
  function select(r){selected=r||null;if(!r){$('profileCard').innerHTML='<div class="empty-avatar">?</div><h2>Meet someone</h2><p>Choose any stick figure in the world to see what they\'re up to.</p>'}else{
    const role=roles[r.role];$('profileCard').innerHTML='<canvas class="profile-avatar" width="100" height="90"></canvas><h2>'+r.name+'</h2><p>'+role.label+'. '+r.name.split(' ')[0]+' is '+r.activity+'.</p><div class="profile-tags"><span>'+r.mood+'</span><span>'+r.activity+'</span></div><div class="profile-stats"><div><b>'+Math.round(r.happy)+'%</b><small>Happiness</small></div><div><b>'+Math.round(r.energy)+'%</b><small>Energy</small></div></div>';
    const c=$('profileCard').querySelector('canvas').getContext('2d');c.translate(50,75);c.scale(2,2);c.strokeStyle='#28352d';c.lineWidth=2.4;c.lineCap='round';c.beginPath();c.moveTo(0,-23);c.lineTo(0,-8);c.moveTo(0,-19);c.lineTo(-8,-11);c.moveTo(0,-19);c.lineTo(8,-11);c.moveTo(0,-8);c.lineTo(-5,0);c.moveTo(0,-8);c.lineTo(5,0);c.stroke();c.fillStyle=r.color;c.beginPath();c.arc(0,-30,7,0,Math.PI*2);c.fill();c.fillStyle=r.color;c.beginPath();c.arc(0,-14,2.3,0,Math.PI*2);c.fill();
  }renderResidents();draw()}
  function tick(t){const dt=Math.min(.04,(t-last)/1000||0);last=t;update(dt);draw();if(Math.floor(t/500)!==Math.floor((t-dt*1000)/500)){updateHud();if(selected)selectProfileOnly()}requestAnimationFrame(tick)}
  function selectProfileOnly(){if(!selected)return;const p=$('profileCard');const tags=p.querySelector('.profile-tags');if(tags){tags.children[1].textContent=selected.activity;p.querySelectorAll('.profile-stats b')[0].textContent=Math.round(selected.happy)+'%';p.querySelectorAll('.profile-stats b')[1].textContent=Math.round(selected.energy)+'%'}}
  function zoom(f){
    const cx=wrap.clientWidth/2,cy=wrap.clientHeight/2;
    const anchor=worldPoint(cx,cy);
    camera.zoom=clamp(camera.zoom*f,.12,2.2);
    camera.x=cx-anchor.x*camera.zoom;camera.y=cy-anchor.y*camera.zoom;
    $('zoomLabel').textContent=Math.round(camera.zoom*100)+'%';draw();
  }
  function focusMap(x,y,z=1){
    camera.zoom=z;camera.x=wrap.clientWidth/2-x*z;camera.y=wrap.clientHeight/2-y*z;
    $('zoomLabel').textContent=Math.round(z*100)+'%';draw();
  }
  function center(){focusMap(WORLD.w/2,WORLD.h/2,Math.min((wrap.clientWidth-32)/WORLD.w,(wrap.clientHeight-32)/WORLD.h)*.96)}
  function pointerPos(e){const r=canvas.getBoundingClientRect();return{x:e.clientX-r.left,y:e.clientY-r.top}}
  canvas.addEventListener('contextmenu',e=>e.preventDefault());canvas.addEventListener('pointerdown',e=>{const p=pointerPos(e),wp=worldPoint(p.x,p.y);const moveFighter=selectedFighter&&selectedFighter.active&&Math.hypot(selectedFighter.x-wp.x,selectedFighter.y-wp.y)<42;drag={startX:p.x,startY:p.y,cx:camera.x,cy:camera.y,moved:false,button:e.button,worldStart:wp,moveFighter};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!drag)return;const p=pointerPos(e),dx=p.x-drag.startX,dy=p.y-drag.startY;if(Math.hypot(dx,dy)>4)drag.moved=true;if(drag.moved){if(drag.moveFighter&&selectedFighter&&selectedFighter.active){selectedFighter.x=clamp(drag.worldStart.x+dx/camera.zoom,45,WORLD.w-45);selectedFighter.y=clamp(drag.worldStart.y+dy/camera.zoom,45,WORLD.h-45)}else{camera.x=drag.cx+dx;camera.y=drag.cy+dy}draw();wrap.classList.add('dragging')}});
  canvas.addEventListener('pointerup',e=>{if(!drag)return;const p=pointerPos(e);if(!drag.moved){const wp=worldPoint(p.x,p.y);let hit=null,best=34/(camera.zoom*camera.zoom);for(let f of fighters){if(!f.active)continue;let d=Math.hypot(f.x-wp.x,f.y-25-wp.y);if(d<best){best=d;hit=f}}if(hit){selectedFighter=hit;renderFighterProfile();renderCastRoster();if(drag.button===2){hit.vy=-9;hit.vx+=hit.facing*5}else showToast('Selected '+hit.name)}else{let near=null,bd=25/(camera.zoom*camera.zoom);for(let r of residents){let d=Math.hypot(r.x-wp.x,r.y-16-wp.y);if(d<bd){bd=d;near=r}}if(near)select(near);else if(drag.button===0&&selectedFighter)fighterAttack(selectedFighter,enemyOf(selectedFighter))}}else if(selectedFighter&&selectedFighter.active){selectedFighter.x=clamp(drag.worldStart.x+(p.x-drag.startX)/camera.zoom,45,WORLD.w-45);selectedFighter.y=clamp(drag.worldStart.y+(p.y-drag.startY)/camera.zoom,45,WORLD.h-45);selectedFighter.vx=0}drag=null;wrap.classList.remove('dragging');draw()});
  $('zoomIn').onclick=()=>zoom(1.15);$('zoomOut').onclick=()=>zoom(.87);$('centerBtn').onclick=center;

  $('pauseBtn').onclick=()=>{paused=!paused;$('pauseBtn').innerHTML=paused?'▶ <span>Resume</span>':'Ⅱ <span>Pause</span>';$('worldState').textContent=paused?'SIMULATION PAUSED':'WORLD SIMULATION'};
  $('aiMode').onchange=e=>{autoBattle=e.target.value==='battle';showToast('AI mode: '+e.target.options[e.target.selectedIndex].text)};
  $('attackBtn').onclick=()=>selectedFighter&&fighterAttack(selectedFighter,enemyOf(selectedFighter));
  $('addTeamBtn').onclick=()=>{const id=nextTeamId++;teams.push({id,name:'Team '+id,color:'#6b9e85'});renderTeams()};
  const limbCanvas=$('limbCanvas'),limbCtx=limbCanvas.getContext('2d'),rigPreview=$('rigPreview'),previewCtx=rigPreview.getContext('2d');
  const rigDefaults={head:[120,24],torso:[120,83],upperArmL:[91,62],forearmL:[72,91],upperArmR:[149,62],forearmR:[168,91],thighL:[105,132],lowerLegL:[91,166],thighR:[135,132],lowerLegR:[149,166]};
  const rigNames={head:'Head',torso:'Torso',upperArmL:'Upper arm (L)',forearmL:'Forearm (L)',upperArmR:'Upper arm (R)',forearmR:'Forearm (R)',thighL:'Thigh (L)',lowerLegL:'Lower leg (L)',thighR:'Thigh (R)',lowerLegR:'Lower leg (R)'};
  let rigParts={},activePart='head',limbPaths=[],activeLimbPath=null;
  function currentRigPart(){return rigParts[activePart]||(rigParts[activePart]={paths:[],x:0,y:0,rotation:0,scale:1})}
  function loadRigPart(){const p=currentRigPart();limbPaths=p.paths.map(path=>path.map(pt=>({...pt})));$('rigX').value=p.x;$('rigY').value=p.y;$('rigRotate').value=p.rotation;$('rigScale').value=Math.round(p.scale*100);paintLimbEditor()}
  function saveRigPart(){const p=currentRigPart();p.paths=limbPaths.map(path=>path.map(pt=>({...pt})));p.x=Number($('rigX').value);p.y=Number($('rigY').value);p.rotation=Number($('rigRotate').value);p.scale=Number($('rigScale').value)/100}
  function drawPaths(target,paths,color,width,transform){target.save();target.strokeStyle=color;target.lineWidth=width;target.lineCap='round';target.lineJoin='round';target.translate(transform.x,transform.y);target.rotate(transform.rotation*Math.PI/180);target.scale(transform.scale,transform.scale);for(const path of paths){if(path.length<2)continue;target.beginPath();path.forEach((pt,i)=>i?target.lineTo(pt.x-120,pt.y-100):target.moveTo(pt.x-120,pt.y-100));target.stroke()}target.restore()}
  function paintLimbEditor(){
    limbCtx.clearRect(0,0,240,200);limbCtx.fillStyle='#f7f9fc';limbCtx.fillRect(0,0,240,200);
    limbCtx.strokeStyle='#c1cbd8';limbCtx.lineWidth=1;limbCtx.setLineDash([3,4]);limbCtx.strokeRect(8,8,224,184);limbCtx.setLineDash([]);
    limbCtx.fillStyle='#63758a';limbCtx.font='10px sans-serif';limbCtx.fillText('Draw '+rigNames[activePart]+' only',12,18);
    limbCtx.strokeStyle=$('customFigureColor').value;limbCtx.lineWidth=4;limbCtx.lineCap='round';limbCtx.lineJoin='round';
    for(const path of limbPaths){if(path.length<2)continue;limbCtx.beginPath();path.forEach((p,i)=>i?limbCtx.lineTo(p.x,p.y):limbCtx.moveTo(p.x,p.y));limbCtx.stroke()}
    if(activeLimbPath&&activeLimbPath.length>1){limbCtx.beginPath();activeLimbPath.forEach((p,i)=>i?limbCtx.lineTo(p.x,p.y):limbCtx.moveTo(p.x,p.y));limbCtx.stroke()}
    $('limbCount').textContent=Object.keys(rigParts).filter(k=>rigParts[k].paths.length).length+' parts drawn';
    paintRigPreview();
  }
  function paintRigPreview(){
    previewCtx.clearRect(0,0,240,200);previewCtx.fillStyle='#f7f9fc';previewCtx.fillRect(0,0,240,200);
    previewCtx.strokeStyle='#d8e0e9';previewCtx.lineWidth=1;previewCtx.beginPath();previewCtx.moveTo(120,8);previewCtx.lineTo(120,192);previewCtx.stroke();
    for(const key of Object.keys(rigDefaults)){const p=rigParts[key];if(!p||!p.paths.length)continue;const [dx,dy]=rigDefaults[key];drawPaths(previewCtx,p.paths,$('customFigureColor').value,4,{x:dx+p.x,y:dy+p.y,rotation:p.rotation,scale:p.scale})}
    const active=rigParts[activePart];if(active&&active.paths.length){const [dx,dy]=rigDefaults[activePart];previewCtx.strokeStyle='#e0a52e';previewCtx.lineWidth=1;previewCtx.beginPath();previewCtx.arc(dx+active.x,dy+active.y,5,0,Math.PI*2);previewCtx.stroke()}
  }
  function openFigureEditor(){rigParts={};activePart='head';$('rigPart').value='head';activeLimbPath=null;$('customFigureName').value='My Figure';$('customFigureColor').value=teams[0]?.color||'#8fc9ff';$('figureEditor').hidden=false;loadRigPart();$('customFigureName').focus()}
  function closeFigureEditor(){$('figureEditor').hidden=true;activeLimbPath=null}
  function limbPoint(e){const r=limbCanvas.getBoundingClientRect();return{x:clamp((e.clientX-r.left)*240/r.width,0,240),y:clamp((e.clientY-r.top)*200/r.height,0,200)}}
  limbCanvas.addEventListener('pointerdown',e=>{e.preventDefault();limbCanvas.setPointerCapture(e.pointerId);activeLimbPath=[limbPoint(e)];paintLimbEditor()});
  limbCanvas.addEventListener('pointermove',e=>{if(!activeLimbPath)return;const p=limbPoint(e),last=activeLimbPath[activeLimbPath.length-1];if(Math.hypot(p.x-last.x,p.y-last.y)>1.5){activeLimbPath.push(p);paintLimbEditor()}});
  limbCanvas.addEventListener('pointerup',()=>{if(activeLimbPath){if(activeLimbPath.length>1)limbPaths.push(activeLimbPath);activeLimbPath=null;saveRigPart();paintLimbEditor()}});
  limbCanvas.addEventListener('pointercancel',()=>{activeLimbPath=null;paintLimbEditor()});
  $('rigPart').onchange=()=>{saveRigPart();activePart=$('rigPart').value;loadRigPart()};
  ['rigX','rigY','rigRotate','rigScale'].forEach(id=>$(id).oninput=()=>{saveRigPart();paintRigPreview()});
  $('customFigureColor').addEventListener('input',()=>{paintLimbEditor()});
  $('undoLimb').onclick=()=>{limbPaths.pop();saveRigPart();paintLimbEditor()};
  $('clearLimbs').onclick=()=>{limbPaths=[];saveRigPart();paintLimbEditor()};
  $('closeFigureEditor').onclick=closeFigureEditor;$('cancelFigure').onclick=closeFigureEditor;
  $('figureEditor').addEventListener('click',e=>{if(e.target===$('figureEditor'))closeFigureEditor()});
  $('createCustomFigure').onclick=()=>{
    saveRigPart();const name=$('customFigureName').value.trim()||'Custom Figure';
    const parts=Object.fromEntries(Object.entries(rigParts).filter(([,p])=>p.paths.length).map(([key,p])=>[key,{paths:p.paths.map(path=>path.map(pt=>({...pt}))),x:p.x,y:p.y,rotation:p.rotation,scale:p.scale}]));
    if(!Object.keys(parts).length){showToast('Draw at least one body part first');return}
    const team=teams[0],color=$('customFigureColor').value,id='custom_'+Date.now();
    const f=createFighter([id,name.replace(/[&<>"']/g,''),color,'hollow',false,100,team.id]);
    f.customRig={parts,defaults:rigDefaults};
    selectedFighter=f;closeFigureEditor();renderCastRoster();renderFighterProfile();draw();showToast(name+' assembled and added to the cast');
  };
  $('addFighterBtn').textContent='+ Custom figure';$('addFighterBtn').onclick=openFigureEditor;
  $('skillBtn').onclick=()=>fighterSkill(selectedFighter);
  $('jumpBtn').onclick=()=>{if(selectedFighter){selectedFighter.vy=-10;selectedFighter.vx+=selectedFighter.facing*4}};
  $('healBtn').onclick=()=>{if(selectedFighter){selectedFighter.hp=selectedFighter.maxHp;selectedFighter.active=true;renderCastRoster();renderFighterProfile()}};
  $('addResidents').onclick=()=>{for(let i=0;i<10;i++)spawnOne();feed('✧','10 new residents arrived','Say hello to the newest neighbours.');renderResidents();showToast('10 new residents joined the valley!')};
  $('searchInput').addEventListener('input',e=>{search=e.target.value.toLowerCase().trim();renderResidents();draw()});
  $('roleFilters').addEventListener('click',e=>{const b=e.target.closest('[data-role]');if(!b)return;filter=b.dataset.role;$('roleFilters').querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));renderResidents();draw()});
  window.addEventListener('resize',resize);
  const tips=['The city connects to suburbs, farmland, woodland and lakeside homes.','Hollow-headed artificial figures have open, unfilled heads.','Solid-headed internet figures have filled heads matching their body color.','Residents can live beyond the city centre.','Select a named character to inspect their model and behavior.'];setInterval(()=>$('tipText').textContent=pick(tips),12000);
  const LOCAL_PACKS_KEY='avaw-local-character-packs-v1';
  function validateBrowserPack(pack){
    if(!pack||typeof pack!=='object'||Array.isArray(pack))throw new Error('character.json must contain a JSON object.');
    pack.id=String(pack.id||'').toLowerCase().replace(/[^a-z0-9_-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,40);
    if(!/^[a-z0-9_-]{1,40}$/.test(pack.id))throw new Error('Invalid character id.');
    if(!String(pack.name||'').trim())throw new Error('Character name is missing.');
    if(pack.color&&!/^#[0-9a-f]{6}$/i.test(pack.color))throw new Error('Color must use #RRGGBB format.');
    if(!Array.isArray(pack.skill?.actions||[]))throw new Error('skill.actions must be an array.');
    const allowed=new Set(['damage_target','heal_self','heal_team','dash_to_target','area_damage','shield']);
    for(const action of (pack.skill?.actions||[]))if(!action||!allowed.has(action.type))throw new Error('Unsupported ability action: '+(action?.type||'unknown'));
    if(pack.behavior!==undefined&&(!pack.behavior||typeof pack.behavior!=='object'||Array.isArray(pack.behavior)))throw new Error('behavior must be a JSON object.');
    pack.hp=clamp(Math.floor(Number(pack.hp)||100),1,10000);pack.color=pack.color||'#8fc9ff';return pack;
  }
  function readLocalPacks(){try{const value=JSON.parse(localStorage.getItem(LOCAL_PACKS_KEY)||'[]');return Array.isArray(value)?value:[]}catch{return []}}
  function addCustomPackToGame(pack){
    const team=teams.find(t=>t.id===Number(pack.team))||teams[0],hp=clamp(Number(pack.hp)||100,1,10000);
    const f=createFighter(['custom_'+pack.id,String(pack.name).slice(0,32),/^#[0-9a-f]{6}$/i.test(pack.color||'')?pack.color:'#8fc9ff',pack.model||'hollow',true,hp,team.id]);
    f.customPack=pack;f.maxHp=hp;f.hp=hp;f.active=true;return f;
  }
  function readFileAsDataURL(file){return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=()=>reject(reader.error||new Error('Could not read image'));reader.readAsDataURL(file)})}
  async function importCharacterFolder(fileList){
    const status=$('characterImportStatus'),files=Array.from(fileList||[]);if(!files.length)return;
    const jsonFiles=files.filter(file=>file.name.toLowerCase()==='character.json');
    if(!jsonFiles.length){status.textContent='No character.json found in that folder.';return}
    const byId=new Map(readLocalPacks().map(pack=>[pack.id,pack]));let imported=0,failed=[];
    for(const file of jsonFiles){try{
      const pack=validateBrowserPack(JSON.parse(await file.text()));
      const jsonPath=(file.webkitRelativePath||file.name).replace(/\\\\/g,'/');
      const root=jsonPath.slice(0,jsonPath.lastIndexOf('/')+1);
      for(const part of Object.values(pack.rig?.parts||{})){
        if(!part||!part.file)continue;
        const wanted=(root+part.file).toLowerCase();
        const imageFile=files.find(candidate=>(candidate.webkitRelativePath||candidate.name).replace(/\\\\/g,'/').toLowerCase()===wanted);
        if(imageFile)part.dataUrl=await readFileAsDataURL(imageFile);
      }
      byId.set(pack.id,pack);imported++;
    }catch(err){failed.push((file.webkitRelativePath||file.name)+': '+err.message)}}
    if(imported){
      try{
        const packs=Array.from(byId.values());localStorage.setItem(LOCAL_PACKS_KEY,JSON.stringify(packs));
        packs.forEach(pack=>{const existing=fighters.find(f=>f.id==='custom_'+pack.id);if(existing){existing.customPack=pack;existing.maxHp=pack.hp;existing.hp=Math.min(existing.hp,existing.maxHp);existing.active=true}else addCustomPackToGame(pack)});
        renderCastRoster();if(selectedFighter)renderFighterProfile();draw();
      }catch(err){status.textContent='Could not save packs in this browser: '+err.message;return}
    }
    status.textContent=imported+' imported'+(failed.length?' · '+failed.length+' skipped':'')+'. Saved in this browser.';
    if(failed.length)console.warn('Character pack import errors:',failed);if(imported)showToast(imported+' character pack(s) imported');
  }
  $('importCharacterBtn').addEventListener('click',()=>$('characterPackInput').click());
  $('characterPackInput').addEventListener('change',event=>{importCharacterFolder(event.target.files);event.target.value=''});
  async function loadCustomCharacterPacks(){
    const loaded=new Set();
    try{
      const response=await fetch('custom-characters/manifest.json',{cache:'no-store'});
      if(response.ok){const manifest=await response.json();for(const entry of (manifest.characters||[])){try{
        const res=await fetch('custom-characters/'+encodeURIComponent(entry.id)+'/character.json');if(!res.ok)continue;
        const pack=validateBrowserPack(await res.json());addCustomPackToGame(pack);loaded.add(pack.id);
      }catch(err){console.warn('Could not load custom character pack:',entry.id,err)}}}
    }catch(err){console.info('No hosted custom character manifest loaded yet')}
    for(const pack of readLocalPacks()){try{const valid=validateBrowserPack(pack);if(!loaded.has(valid.id))addCustomPackToGame(valid)}catch(err){console.warn('Could not load locally imported pack:',err)}}
    renderCastRoster();if(selectedFighter)renderFighterProfile();
  }
  seed();seedCast();loadCustomCharacterPacks();renderTeams();renderResidents();renderFeed();resize();center();requestAnimationFrame(tick);
})();