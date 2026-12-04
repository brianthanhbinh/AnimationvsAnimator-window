(() => {
  const canvas = document.getElementById('world');
  const ctx = canvas.getContext('2d');
  const wrap = document.getElementById('canvasWrap');
  const $ = id => document.getElementById(id);
  const WORLD = {w:1900,h:1320};
  const roles = {
    builder:{label:'Builder',color:'#d7ad72',work:'building a new home',icon:'⌂'},
    gardener:{label:'Gardener',color:'#a5d47c',work:'looking after the gardens',icon:'❀'},
    scholar:{label:'Scholar',color:'#a5c8e7',work:'reading at the library',icon:'✧'},
    artist:{label:'Artist',color:'#d5a5db',work:'making something creative',icon:'✎'},
    explorer:{label:'Explorer',color:'#e6c77b',work:'exploring the valley',icon:'⌖'},
    musician:{label:'Musician',color:'#e6a8a0',work:'playing a tune in the square',icon:'♫'},
    healer:{label:'Healer',color:'#8ed6c3',work:'helping a neighbour feel better',icon:'✚'},
    baker:{label:'Baker',color:'#e3b88d',work:'making fresh bread',icon:'♨'},
    teacher:{label:'Teacher',color:'#b8b1e7',work:'sharing something interesting',icon:'✦'},
    citizen:{label:'Citizen',color:'#d3d9c8',work:'enjoying a peaceful day',icon:'•'}
  };
  const firstNames=['Ari','Milo','Nia','Theo','Luna','Kai','Ivy','Ezra','Remy','Zoe','Finn','Mira','Jules','Asha','Noah','Pip','Tali','Orin','Cleo','Beau','Sage','Kiko','Rin','Eli','Nova','Ollie','Uma','Kit','Lio','Skye','Aven','Moss'];
  const lastNames=['Pebble','Willow','Brook','Fern','Cloud','Maple','Morrow','Bramble','Sunny','Thistle','Meadow','River','Pine','Clover','Dawn','Wren'];
  const roleKeys=Object.keys(roles);
  const residents=[];
  const districts=[
    {name:'Sunmeadow',x:180,y:150,w:570,h:430,color:'#a7c987'},
    {name:'Little Town',x:790,y:110,w:850,h:520,color:'#d5b984'},
    {name:'Bluewater',x:150,y:730,w:610,h:420,color:'#7fb8bd'},
    {name:'Whispering Grove',x:1020,y:760,w:720,h:430,color:'#9ab18a'}
  ];
  const camera={x:0,y:0,zoom:1};
  let selected=null,paused=false,gameTime=8*60,day=1,filter='all',search='',last=0,drag=null,toastTimer=0,feedEvents=[];
  const rand=(a,b)=>a+Math.random()*(b-a);
  const pick=a=>a[Math.floor(Math.random()*a.length)];
  const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
  function randomName(){return pick(firstNames)+' '+pick(lastNames)}
  function districtAt(x,y){return districts.reduce((best,d)=>Math.hypot(x-(d.x+d.w/2),y-(d.y+d.h/2))<Math.hypot(x-(best.x+best.w/2),y-(best.y+best.h/2))?d:best,districts[0])}
  function spawnOne(){
    const d=pick(districts),role=pick(roleKeys);
    const r={id:crypto.randomUUID?crypto.randomUUID():String(Date.now()+Math.random()),name:randomName(),role,color:roles[role].color,x:rand(d.x+35,d.x+d.w-35),y:rand(d.y+35,d.y+d.h-35),vx:0,vy:0,targetX:0,targetY:0,energy:rand(55,100),happy:rand(65,99),friendship:rand(25,90),age:Math.floor(rand(18,90)),mood:pick(['Cheerful','Curious','Calm','Thoughtful','Bouncy']),activity:'wandering',timer:rand(0,4),size:rand(.82,1.16),phase:rand(0,6.28),skin:pick(['#f5f1df','#e8ebd9','#d9e4d2','#fff4dc']),district:d.name,hat:Math.random()<.12,scarf:Math.random()<.18};
    residents.push(r);chooseTarget(r);return r;
  }
  function chooseTarget(r){
    const d=districts.find(x=>x.name===r.district)||districtAt(r.x,r.y);
    const roll=Math.random();
    if(roll<.28){r.activity='socializing';const friends=residents.filter(x=>x!==r&&x.district===r.district);const friend=friends.length?pick(friends):r;r.targetX=friend.x+rand(-24,24);r.targetY=friend.y+rand(-24,24)}
    else if(roll<.54){r.activity='working';r.targetX=rand(d.x+50,d.x+d.w-50);r.targetY=rand(d.y+50,d.y+d.h-50)}
    else if(roll<.76){r.activity='relaxing';r.targetX=rand(d.x+50,d.x+d.w-50);r.targetY=rand(d.y+50,d.y+d.h-50)}
    else{r.activity='wandering';r.targetX=rand(d.x+30,d.x+d.w-30);r.targetY=rand(d.y+30,d.y+d.h-30)}
    r.timer=rand(3,9);
  }
  
  const CAST=[
  ['orange_solid','Solid Orange','#ff7900','solid',false,110],['orange_hollow','TSC','#ff7900','hollow',true,145],['hollow_black','TCO','#242424','hollow',true,145],['hollow_gray','Hacker / Victim','#9ba0a5','hollow',true,100],['hollow_red','TDL','#ef3434','hollow',true,140],['red','Red','#d63d3d','solid',false,110],['blue','Blue','#48bfe9','solid',false,110],['green','Green','#82cf48','solid',false,110],['yellow','Yellow','#f3c74f','solid',true,110],['purple','Purple','#a65de3','solid',true,125],['king_orange','King Orange','#c66b20','solid',true,155],['agent','Agent','#444b5c','solid',true,120],['primal','Primal','#95623c','rough',true,145],['hazard','Hazard','#55565b','hazard',true,140],['ballista','Ballista','#a8b2c2','pixel',true,125],['mitsi','Mitsi','#f4f0e5','mitsi',false,100]];
  const fighters=[];let selectedFighter=null,autoBattle=true;
  function createFighter(d){let [id,name,color,model,special,hp]=d,old=fighters.find(f=>f.id===id);if(old){old.active=true;old.hp=old.maxHp;return old}let i=CAST.indexOf(d),f={id,name,color,model,special,maxHp:hp,hp,x:780+rand(-130,130),y:610+rand(-90,90),vx:0,phase:rand(0,6),facing:1,active:true,team:[0,1,5,6,7,8,10,12,14].includes(i)?0:1,cooldown:0,skillCooldown:rand(1,3),effect:0,stun:0,wins:0,brain:newBrain(),lastEnemyHp:null,lastSelfHp:hp};fighters.push(f);return f}
  function newBrain(){return{w1:Array.from({length:8},()=>Array.from({length:6},()=>Math.random()*.8-.4)),b1:Array.from({length:8},()=>Math.random()*.2-.1),w2:Array.from({length:3},()=>Array.from({length:8},()=>Math.random()*.7-.35)),b2:[0,0,0],last:null}}
  function nnForward(brain,features){const h=brain.w1.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*features[j],brain.b1[i])));const o=brain.w2.map((row,i)=>Math.tanh(row.reduce((v,w,j)=>v+w*h[j],brain.b2[i])));brain.last={h,o};return o}
  function nnLearn(brain,reward){if(!brain.last)return;const {h,o}=brain.last,rate=.012*clamp(reward,-1,1);for(let i=0;i<3;i++){const grad=(1-o[i]*o[i])*rate;for(let j=0;j<8;j++)brain.w2[i][j]=clamp(brain.w2[i][j]+grad*h[j],-2,2);brain.b2[i]=clamp(brain.b2[i]+grad,-2,2)}brain.last=null}
  function seedCast(){[0,1,2,3,4,5].forEach(i=>createFighter(CAST[i]));selectedFighter=fighters[0];renderCastRoster()}
  function renderCastRoster(){let el=$('castRoster');el.innerHTML=CAST.map(d=>{let f=fighters.find(x=>x.id===d[0]);return '<button class="cast-chip '+(f&&f.active?'active':'off')+' '+(selectedFighter&&selectedFighter.id===d[0]?'selected':'')+'" data-cast="'+d[0]+'"><i class="swatch" style="background:'+d[2]+'"></i>'+d[1]+'</button>'}).join('');el.querySelectorAll('[data-cast]').forEach(b=>b.onclick=()=>{let d=CAST.find(x=>x[0]===b.dataset.cast),f=fighters.find(x=>x.id===d[0]);if(!f)f=createFighter(d);else{f.active=true;f.hp=f.maxHp}selectedFighter=f;renderCastRoster();renderFighterProfile();draw()});$('castCount').textContent=fighters.filter(f=>f.active).length+' active'}
  function renderFighterProfile(){let f=selectedFighter;if(!f)return;$('profileCard').innerHTML='<div class="empty-avatar" style="background:'+f.color+'">'+f.name[0]+'</div><h2>'+f.name+'</h2><p>Animation vs Animator fighter · '+(f.special?'Special ability':'Standard fighter')+'</p><div class="profile-tags"><span>Team '+(f.team?'Blue':'Orange')+'</span><span>'+(f.active?'Active':'Disabled')+'</span></div><div class="profile-stats"><div><b>'+Math.ceil(f.hp)+'/'+f.maxHp+'</b><small>Health</small></div><div><b>'+f.wins+'</b><small>Wins</small></div></div>'}
  function enemyOf(f){return fighters.filter(x=>x.active&&x!==f&&x.team!==f.team).sort((a,b)=>Math.hypot(a.x-f.x,a.y-f.y)-Math.hypot(b.x-f.x,b.y-f.y))[0]}
  function hitFighter(t,n,src){if(!t||!t.active)return;t.hp=Math.max(0,t.hp-n);t.stun=.2;t.effect=.4;t.vx+=(src.x<t.x?1:-1)*3;if(t.hp<=0){t.active=false;if(src)src.wins++;feed('✦',(src?src.name+' won':'Fighter disabled'),t.name+' can be summoned again.');renderCastRoster();if(selectedFighter===t){selectedFighter=src||fighters.find(x=>x.active);renderFighterProfile()}}}
  function fighterAttack(f,t){if(!f||!f.active||!t||!t.active||f.cooldown>0)return;f.cooldown=.6;f.facing=t.x>=f.x?1:-1;f.effect=.25;hitFighter(t,9+Math.random()*4,f)}
  function fighterSkill(f){if(!f||!f.active||!f.special||f.skillCooldown>0){showToast('Special is not ready');return}let t=enemyOf(f);f.skillCooldown=5;f.effect=1;if(t)hitFighter(t,f.id==='orange_hollow'?23:16,f);if(f.id==='blue')f.hp=Math.min(f.maxHp,f.hp+20);if(f.id==='green')fighters.filter(x=>x.active&&x.team===f.team).forEach(x=>x.hp=Math.min(x.maxHp,x.hp+12));if(f.id==='purple'){f.vx+=f.facing*12;f.vy=-9}showToast(f.name+' used a special ability');renderFighterProfile()}
  function drawFighter(f){if(!f.active)return;ctx.save();ctx.translate(f.x,f.y+Math.sin(f.phase*2)*1.5);let bob=Math.sin(f.phase*3)*2,walk=Math.sin(f.phase*2.3)*5,dark='#26312b';if(selectedFighter===f){ctx.strokeStyle='#fff2a4';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,-25,19,39,0,0,Math.PI*2);ctx.stroke()}if(f.effect>0){ctx.strokeStyle=f.color;ctx.lineWidth=3;ctx.beginPath();ctx.arc(0,-27,19+(1-f.effect)*18,0,Math.PI*2);ctx.stroke()}ctx.lineCap='round';ctx.strokeStyle=dark;ctx.lineWidth=f.model==='rough'?5:3;ctx.beginPath();ctx.moveTo(0,-31+bob);ctx.lineTo(0,-10);ctx.moveTo(0,-25+bob);ctx.lineTo(-9,-15);ctx.moveTo(0,-25+bob);ctx.lineTo(9,-15);ctx.moveTo(0,-10);ctx.lineTo(-6+walk,0);ctx.moveTo(0,-10);ctx.lineTo(6-walk,0);ctx.stroke();if(f.model==='mitsi'){ctx.fillStyle='#c5c6c7';ctx.beginPath();ctx.moveTo(-9,-24);ctx.lineTo(10,-24);ctx.lineTo(14,-7);ctx.lineTo(-13,-7);ctx.fill();ctx.strokeStyle='#30343a';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(-2,-40);ctx.quadraticCurveTo(-17,-39,-14,-23);ctx.stroke()}if(f.model==='hazard'){ctx.strokeStyle=f.color;ctx.beginPath();ctx.moveTo(-8,-40);ctx.lineTo(-13,-29);ctx.lineTo(-8,-19);ctx.moveTo(8,-40);ctx.lineTo(13,-29);ctx.lineTo(8,-19);ctx.stroke()}if(f.model==='pixel'){ctx.setLineDash([3,2]);ctx.stroke()}ctx.fillStyle=f.model==='hollow'?'#fff':f.color;ctx.beginPath();ctx.arc(0,-39+bob,7,0,Math.PI*2);ctx.fill();ctx.strokeStyle=dark;ctx.lineWidth=1;ctx.stroke();if(f.model==='hollow'){ctx.strokeStyle=f.color;ctx.lineWidth=2;ctx.beginPath();ctx.arc(0,-39+bob,9,0,Math.PI*2);ctx.stroke()}if(f.id==='king_orange'){ctx.fillStyle='#f3c64f';ctx.fillRect(-9,-49,18,4);ctx.fillRect(-6,-54,4,6);ctx.fillRect(3,-54,4,6)}ctx.fillStyle=dark;ctx.font='bold 9px DM Sans';ctx.textAlign='center';ctx.fillText(f.name,0,-57);ctx.fillStyle='#45554a';ctx.fillRect(-12,8,24,3);ctx.fillStyle=f.hp/f.maxHp>.5?'#b9e17b':'#ed9b79';ctx.fillRect(-12,8,24*Math.max(0,f.hp/f.maxHp),3);ctx.restore()}
  function updateFighters(dt){for(let f of fighters){if(!f.active)continue;f.phase+=dt*5;f.cooldown=Math.max(0,f.cooldown-dt);f.skillCooldown=Math.max(0,f.skillCooldown-dt);f.effect=Math.max(0,f.effect-dt);f.stun=Math.max(0,f.stun-dt);if(Math.abs(f.vy)>.01){f.y+=f.vy*dt;f.vy+=34*dt;if(f.y>610){f.y=610;f.vy=0}}if(!autoBattle||f.stun>0){f.x=clamp(f.x+f.vx*dt*22,45,WORLD.w-45);f.vx*=.88;continue}let t=enemyOf(f);if(!t)continue;let dx=t.x-f.x,dy=t.y-f.y,dist=Math.hypot(dx,dy)||1;f.facing=dx>=0?1:-1;if(f.lastEnemyHp!==null)nnLearn(f.brain,((f.lastEnemyHp-t.hp)-(f.lastSelfHp-f.hp)*1.2)/Math.max(1,f.maxHp));f.lastEnemyHp=t.hp;f.lastSelfHp=f.hp;let out=nnForward(f.brain,[clamp(dx/260,-1,1),clamp(dy/160,-1,1),f.hp/f.maxHp*2-1,t.hp/t.maxHp*2-1,clamp(f.cooldown/1.5,0,1),0]);if(dist>44){let speed=31+Math.max(0,out[1])*27;f.vx+=(dx/dist*speed-f.vx)*Math.min(1,dt*2.4);f.x+=f.vx*dt;f.y+=clamp(dy/dist*speed*dt,-12,12)}else if(f.cooldown<=0&&out[0]>-.45)fighterAttack(f,t);if(f.special&&f.skillCooldown<=0&&dist<165&&out[2]>-.25)fighterSkill(f);f.x=clamp(f.x,45,WORLD.w-45);f.y=clamp(f.y,430,850)}}

  function seed(){for(let i=0;i<320;i++)spawnOne();feed('🌱','A new day begins','The valley is full of life.');feed('🏡','Little Town is growing','Builders are planning a new neighbourhood.');}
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
  function drawWorld(){
    const w=canvas.clientWidth,h=canvas.clientHeight;ctx.clearRect(0,0,w,h);ctx.save();ctx.translate(camera.x,camera.y);ctx.scale(camera.zoom,camera.zoom);
    ctx.fillStyle='#9ebd82';ctx.fillRect(0,0,WORLD.w,WORLD.h);
    // Soft meadow patches and paths
    for(let i=0;i<90;i++){const x=(i*197)%WORLD.w,y=(i*313)%WORLD.h;ellipse(x,y,rand(18,42),rand(10,25),i%2?'#a8c88b':'#96b77b')}
    ctx.strokeStyle='#dfd0a0';ctx.lineWidth=34;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(0,620);ctx.bezierCurveTo(420,590,500,700,900,650);ctx.bezierCurveTo(1230,610,1300,730,1900,660);ctx.stroke();ctx.beginPath();ctx.moveTo(900,0);ctx.bezierCurveTo(850,330,1040,420,930,650);ctx.bezierCurveTo(800,900,970,1050,900,1320);ctx.stroke();
    // Lake
    ellipse(430,920,270,170,'#77b5bf');ellipse(430,920,235,138,'#83c4c8');ctx.strokeStyle='#c3e3d8';ctx.lineWidth=5;ctx.beginPath();ctx.ellipse(430,920,220,125,0,0,Math.PI*2);ctx.stroke();
    // District areas and landmarks
    roundRect(795,110,830,510,26,'#d8c18e');roundRect(815,130,790,470,20,'#ddc99a');
    for(let i=0;i<8;i++){drawHouse(890+(i%4)*170,215+Math.floor(i/4)*235,82,70,['#e7c99b','#d7b0a0','#c8d2a3'][i%3])}
    roundRect(1080,805,570,320,25,'#a9c29a');for(let i=0;i<20;i++)drawTree(1080+(i*83)%570,810+(i*61)%300,.8+((i%3)*.12));
    // garden and plaza
    roundRect(230,200,420,280,22,'#b7d391');for(let i=0;i<26;i++){const x=255+(i*53)%370,y=220+(i*79)%240;ellipse(x,y,5,5,['#f3d78e','#e6a6aa','#d7b1e7'][i%3])}
    roundRect(840,360,210,150,12,'#c2a879');ellipse(945,432,40,22,'#84c2c0');roundRect(930,420,30,26,5,'#e6d8b3');
    // forest trees
    for(let i=0;i<65;i++){const x=1130+(i*89)%700,y=750+(i*127)%510;drawTree(x,y,.8+(i%4)*.1)}
    // scattered rocks and sign
    for(let i=0;i<35;i++){const x=(i*167+80)%WORLD.w,y=(i*223+90)%WORLD.h;ellipse(x,y,rand(3,8),rand(2,5),'#859879')}
    ctx.fillStyle='#4e684b';ctx.font='bold 27px DM Sans';ctx.fillText('SUNMEADOW',270,175);ctx.fillText('LITTLE TOWN',1090,155);ctx.fillText('BLUEWATER',330,1135);ctx.fillText('WHISPERING GROVE',1190,780);
    // Residents
    for(const r of residents){if(filter!=='all'&&r.role!==filter)continue;if(search&&!r.name.toLowerCase().includes(search))continue;drawStick(r)}
    for(const f of fighters)drawFighter(f);
    ctx.restore();
  }
  function drawStick(r){
    const {x,y}=r;ctx.save();ctx.translate(x,y+Math.sin(r.phase)*1.8);ctx.scale(r.size,r.size);
    ellipse(0,1,7,3,'#687b60');if(selected===r){ctx.strokeStyle='#fff7b0';ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(0,-14,15,24,0,0,Math.PI*2);ctx.stroke()}
    const bob=Math.sin(r.phase*2)*1.5,leg=Math.sin(r.phase*1.8)*4,arm=Math.cos(r.phase*1.8)*3;
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle='#26312b';ctx.lineWidth=3;
    // torso and neck
    ctx.beginPath();ctx.moveTo(0,-23+bob);ctx.lineTo(0,-8);ctx.stroke();
    // head
    ellipse(0,-29+bob,7.3,7.5,r.skin);ctx.strokeStyle='#344038';ctx.lineWidth=1.1;ctx.beginPath();ctx.arc(0,-29+bob,7.3,0,Math.PI*2);ctx.stroke();
    // eyes
    ellipse(-2.4,-30+bob,0.7,.9,'#334039');ellipse(2.4,-30+bob,0.7,.9,'#334039');
    // arms and legs
    ctx.strokeStyle='#26312b';ctx.lineWidth=2.5;ctx.beginPath();ctx.moveTo(0,-19+bob);ctx.lineTo(-8,-11+arm);ctx.moveTo(0,-19+bob);ctx.lineTo(8,-11-arm);ctx.moveTo(0,-8);ctx.lineTo(-5+leg,-1);ctx.moveTo(0,-8);ctx.lineTo(5-leg,-1);ctx.stroke();
    // role accessory accents
    if(r.hat){ctx.fillStyle=r.color;ctx.beginPath();ctx.ellipse(0,-36+bob,8,3,0,Math.PI,Math.PI*2);ctx.fill();ctx.fillRect(-5,-40+bob,10,4)}
    if(r.scarf){ctx.strokeStyle=r.color;ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(-2,-20+bob);ctx.lineTo(5,-17+bob);ctx.lineTo(8,-12+bob);ctx.stroke()}
    ctx.fillStyle=r.color;ctx.beginPath();ctx.arc(0,-14+bob,2.3,0,Math.PI*2);ctx.fill();
    if(selected===r){ctx.fillStyle='#203226';ctx.font='bold 9px DM Sans';ctx.textAlign='center';ctx.fillText(r.name.split(' ')[0],0,-47)}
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
    if(Math.random()<dt*.04){const r=pick(residents);feed(pick(['☀','✿','♫','⌂','✧']),r.name+' is '+pick(['making a new friend','taking a little break','sharing a good idea','exploring somewhere new']),roles[r.role].label+' · '+r.district)}
  }
  function updateHud(){
    $('population').textContent=residents.length;$('happiness').textContent=Math.round(residents.reduce((a,r)=>a+r.happy,0)/residents.length)+'%';
    $('clock').textContent='Day '+day+' · '+String(Math.floor(gameTime/60)).padStart(2,'0')+':'+String(Math.floor(gameTime%60)).padStart(2,'0');
    $('visibleCount').textContent=filtered().length+' residents';
  }
  function filtered(){return residents.filter(r=>(filter==='all'||r.role===filter)&&(!search||r.name.toLowerCase().includes(search)))}
  function renderResidents(){
    const arr=filtered().slice().sort((a,b)=>a.name.localeCompare(b.name)).slice(0,45);
    $('residentList').innerHTML=arr.map(r=>'<button class="resident-row '+(selected===r?'selected':'')+'" data-id="'+r.id+'"><span class="mini-avatar" style="background:'+r.color+'">'+r.name[0]+'</span><span class="resident-meta"><strong>'+r.name+'</strong><small>'+roles[r.role].label+' · '+r.district+'</small></span><span class="resident-mood">'+(r.happy>85?'✦':r.happy>65?'☺':'◌')+'</span></button>').join('');
    $('residentList').querySelectorAll('[data-id]').forEach(el=>el.addEventListener('click',()=>select(residents.find(r=>r.id===el.dataset.id))));
    updateHud();
  }
  function select(r){selected=r||null;if(!r){$('profileCard').innerHTML='<div class="empty-avatar">?</div><h2>Meet someone</h2><p>Choose any stick figure in the world to see what they\'re up to.</p>'}else{
    const role=roles[r.role];$('profileCard').innerHTML='<canvas class="profile-avatar" width="100" height="90"></canvas><h2>'+r.name+'</h2><p>'+role.label+' of '+r.district+'. '+r.name.split(' ')[0]+' is '+role.work+'.</p><div class="profile-tags"><span>'+r.mood+'</span><span>'+r.activity+'</span></div><div class="profile-stats"><div><b>'+Math.round(r.happy)+'%</b><small>Happiness</small></div><div><b>'+Math.round(r.energy)+'%</b><small>Energy</small></div></div>';
    const c=$('profileCard').querySelector('canvas').getContext('2d');c.translate(50,75);c.scale(2,2);c.strokeStyle='#28352d';c.lineWidth=2.4;c.lineCap='round';c.beginPath();c.moveTo(0,-23);c.lineTo(0,-8);c.moveTo(0,-19);c.lineTo(-8,-11);c.moveTo(0,-19);c.lineTo(8,-11);c.moveTo(0,-8);c.lineTo(-5,0);c.moveTo(0,-8);c.lineTo(5,0);c.stroke();c.fillStyle=r.skin;c.beginPath();c.arc(0,-30,7,0,Math.PI*2);c.fill();c.fillStyle=r.color;c.beginPath();c.arc(0,-14,2.3,0,Math.PI*2);c.fill();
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
  const tips=['Residents are happier when they have places to relax and people to talk to.','Every resident has a favourite kind of work and their own daily rhythm.','Try zooming out to see the whole valley at once.','Click a resident to learn their name, job, and current mood.','Invite more residents and watch new friendships form.'];setInterval(()=>$('tipText').textContent=pick(tips),12000);
  seed();seedCast();renderResidents();renderFeed();resize();center();requestAnimationFrame(tick);
})();