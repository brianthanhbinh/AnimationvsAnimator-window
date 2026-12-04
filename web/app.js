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
  canvas.addEventListener('pointerdown',e=>{const p=pointerPos(e);drag={startX:p.x,startY:p.y,cx:camera.x,cy:camera.y,moved:false};canvas.setPointerCapture(e.pointerId)});
  canvas.addEventListener('pointermove',e=>{if(!drag)return;const p=pointerPos(e),dx=p.x-drag.startX,dy=p.y-drag.startY;if(Math.hypot(dx,dy)>4)drag.moved=true;if(drag.moved){camera.x=drag.cx+dx;camera.y=drag.cy+dy;draw();wrap.classList.add('dragging')}});
  canvas.addEventListener('pointerup',e=>{if(!drag)return;const p=pointerPos(e);if(!drag.moved){const wp=worldPoint(p.x,p.y);let nearest=null,best=25/(camera.zoom*camera.zoom);for(const r of residents){const d=Math.hypot(r.x-wp.x,r.y-16-wp.y);if(d<best){best=d;nearest=r}}if(nearest)select(nearest);else select(null)}drag=null;wrap.classList.remove('dragging')});
  $('zoomIn').onclick=()=>zoom(1.15);$('zoomOut').onclick=()=>zoom(.87);$('centerBtn').onclick=center;
  $('pauseBtn').onclick=()=>{paused=!paused;$('pauseBtn').innerHTML=paused?'▶ <span>Resume</span>':'Ⅱ <span>Pause</span>';$('worldState').textContent=paused?'SIMULATION PAUSED':'WORLD SIMULATION'};
  $('addResidents').onclick=()=>{for(let i=0;i<10;i++)spawnOne();feed('✧','10 new residents arrived','Say hello to the newest neighbours.');renderResidents();showToast('10 new residents joined the valley!')};
  $('searchInput').addEventListener('input',e=>{search=e.target.value.toLowerCase().trim();renderResidents();draw()});
  $('roleFilters').addEventListener('click',e=>{const b=e.target.closest('[data-role]');if(!b)return;filter=b.dataset.role;$('roleFilters').querySelectorAll('.filter').forEach(x=>x.classList.toggle('active',x===b));renderResidents();draw()});
  window.addEventListener('resize',resize);
  const tips=['Residents are happier when they have places to relax and people to talk to.','Every resident has a favourite kind of work and their own daily rhythm.','Try zooming out to see the whole valley at once.','Click a resident to learn their name, job, and current mood.','Invite more residents and watch new friendships form.'];setInterval(()=>$('tipText').textContent=pick(tips),12000);
  seed();renderResidents();renderFeed();resize();center();requestAnimationFrame(tick);
})();