(()=>{
'use strict';
const $=id=>document.getElementById(id);
const names=['head','torso','upperArmL','forearmL','upperArmR','forearmR','thighL','lowerLegL','thighR','lowerLegR','extra'];
const labels={head:'Head',torso:'Torso',upperArmL:'Left upper arm',forearmL:'Left forearm',upperArmR:'Right upper arm',forearmR:'Right forearm',thighL:'Left thigh',lowerLegL:'Left lower leg',thighR:'Right thigh',lowerLegR:'Right lower leg',extra:'Extra detail'};
const anchors={head:[0,-145],torso:[0,-35],upperArmL:[-42,-75],forearmL:[-68,-22],upperArmR:[42,-75],forearmR:[68,-22],thighL:[-23,48],lowerLegL:[-30,112],thighR:[23,48],lowerLegR:[30,112],extra:[0,0]};
const parts={};names.forEach(n=>parts[n]={data:'',x:0,y:0,rotation:0,scale:100,undo:[]});
const canvas=$('drawCanvas'),ctx=canvas.getContext('2d'),preview=$('previewCanvas'),pctx=preview.getContext('2d');
let active='head',drawing=false,last=null;
function loadPart(){const p=parts[active];$('activePartTitle').textContent=labels[active];$('partX').value=p.x;$('partY').value=p.y;$('partRotation').value=p.rotation;$('partScale').value=p.scale;ctx.clearRect(0,0,500,500);if(p.data){const im=new Image();im.onload=()=>ctx.drawImage(im,0,0,500,500);im.src=p.data}renderPreview();renderPartList()}
function saveUndo(){const p=parts[active];p.undo.push(canvas.toDataURL('image/png'));if(p.undo.length>25)p.undo.shift()}
function persistDrawing(){parts[active].data=canvas.toDataURL('image/png');renderPreview()}
function choosePart(v){if(!names.includes(v))return;active=v;$('partSelect').value=v;loadPart()}
function renderPartList(){$('partList').innerHTML='';names.forEach(n=>{const b=document.createElement('button');b.textContent=(parts[n].data?'● ':'○ ')+labels[n];b.className=n===active?'active':'';b.onclick=()=>choosePart(n);$('partList').appendChild(b)})}
function renderPreview(){
 pctx.clearRect(0,0,420,520);pctx.save();pctx.translate(210,260);pctx.strokeStyle='#40515b';pctx.setLineDash([4,5]);pctx.beginPath();pctx.moveTo(0,-205);pctx.lineTo(0,205);pctx.stroke();pctx.setLineDash([]);
 const color=$('charColor').value;
 names.forEach(n=>{const p=parts[n];if(!p.data)return;const im=new Image();im.onload=()=>{const [ax,ay]=anchors[n];pctx.save();pctx.translate(210,260);pctx.translate(ax+p.x,ay+p.y);pctx.rotate(p.rotation*Math.PI/180);const scale=p.scale/100;pctx.scale(scale,scale);pctx.drawImage(im,-110,-110,220,220);pctx.restore()};im.src=p.data});
 pctx.restore();$('previewCanvas').dataset.color=color;
}
function pointerPos(e){const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height}}
canvas.addEventListener('pointerdown',e=>{drawing=true;canvas.setPointerCapture(e.pointerId);saveUndo();last=pointerPos(e)});
canvas.addEventListener('pointermove',e=>{if(!drawing)return;const pos=pointerPos(e);ctx.save();ctx.lineCap='round';ctx.lineJoin='round';ctx.lineWidth=Number($('brushSize').value);ctx.globalCompositeOperation=$('drawTool').value==='eraser'?'destination-out':'source-over';ctx.strokeStyle=$('brushColor').value;ctx.beginPath();ctx.moveTo(last.x,last.y);ctx.lineTo(pos.x,pos.y);ctx.stroke();ctx.restore();last=pos});
function endDraw(){if(!drawing)return;drawing=false;last=null;persistDrawing();renderPartList()}
canvas.addEventListener('pointerup',endDraw);canvas.addEventListener('pointercancel',endDraw);
$('partSelect').onchange=e=>choosePart(e.target.value);
$('undoBtn').onclick=()=>{const p=parts[active];if(!p.undo.length)return;const im=new Image();im.onload=()=>{ctx.clearRect(0,0,500,500);ctx.drawImage(im,0,0);persistDrawing();renderPartList()};im.src=p.undo.pop()};
$('clearBtn').onclick=()=>{saveUndo();ctx.clearRect(0,0,500,500);persistDrawing();renderPartList()};
[['partX','x'],['partY','y'],['partRotation','rotation'],['partScale','scale']].forEach(([id,key])=>$(id).oninput=e=>{parts[active][key]=Number(e.target.value);renderPreview()});
$('charColor').oninput=renderPreview;
$('charName').oninput=()=>{if(!$('charId').dataset.touched)$('charId').value=$('charName').value.toLowerCase().trim().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,40)};
$('charId').oninput=()=>$('charId').dataset.touched='1';
function getSkill(){const parsed=JSON.parse($('skillCode').value);if(!parsed||!Array.isArray(parsed.actions))throw new Error('Script must be an object with an actions array.');const allowed=['damage_target','heal_self','heal_team','dash_to_target','area_damage','shield'];for(const a of parsed.actions)if(!allowed.includes(a.type))throw new Error('Unsupported action: '+a.type);return parsed}
$('formatScript').onclick=()=>{try{$('skillCode').value=JSON.stringify(getSkill(),null,2);$('scriptStatus').textContent='JSON formatted.'}catch(e){$('scriptStatus').textContent=e.message}};
$('validateScript').onclick=()=>{try{getSkill();$('scriptStatus').textContent='Script is valid.'}catch(e){$('scriptStatus').textContent='Error: '+e.message}};
function safeId(s){return String(s||'character').toLowerCase().replace(/[^a-z0-9_-]+/g,'-').replace(/^-+|-+$/g,'').slice(0,40)||'character'}
function buildPack(){
 const id=safeId($('charId').value),skill=getSkill(),rig={};
 names.forEach(n=>{rig[n]={file:parts[n].data?'sprites/parts/'+n+'.png':null,x:parts[n].x,y:parts[n].y,rotation:parts[n].rotation,scale:parts[n].scale}});
 const pack={format:'avaw-character-pack-v1',id,name:$('charName').value.trim()||'Unnamed',color:$('charColor').value,model:$('charModel').value,hp:Math.max(1,Math.min(10000,Number($('charHp').value)||100)),behavior:{moveSpeed:Math.max(0,Number($('moveSpeed').value)||0),preferredRange:Math.max(0,Number($('preferredRange').value)||0),attackRange:Math.max(0,Number($('attackRange').value)||0)},rig,skill:{name:$('skillName').value||'Special',cooldown:Math.max(.5,Number($('skillCooldown').value)||5),actions:skill.actions}};
 return {id,pack,skill};
}
function canvasBlob(data){return new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>{const c=document.createElement('canvas');c.width=500;c.height=500;c.getContext('2d').drawImage(im,0,0);c.toBlob(b=>b?resolve(b):reject(new Error('Could not encode drawing.')),'image/png')};im.onerror=reject;im.src=data})}
async function exportFolder(){
 const status=$('exportStatus');let built;try{built=buildPack()}catch(e){status.textContent='Fix script first: '+e.message;return}
 const files=[['character.json',JSON.stringify(built.pack,null,2)],['scripts/ability.json',JSON.stringify(built.skill,null,2)],['README.txt','AVA Character Pack\n\nImport this folder in AVAW using Team Manager > Import pack.\nDrawings are stored in sprites/parts as transparent PNG files.\nAbility actions are restricted to the supported AVAW action list.\n']];
 for(const n of names)if(parts[n].data){const blob=await canvasBlob(parts[n].data);files.push(['sprites/parts/'+n+'.png',blob])}
 try{
  if(window.showDirectoryPicker){
   const root=await window.showDirectoryPicker({id:'avaw-character-export',mode:'readwrite',startIn:'downloads'});
   const dir=await root.getDirectoryHandle(built.id,{create:true});
   for(const [path,content] of files){const segments=path.split('/');let parent=dir;for(const segment of segments.slice(0,-1))parent=await parent.getDirectoryHandle(segment,{create:true});const handle=await parent.getFileHandle(segments.at(-1),{create:true});const writable=await handle.createWritable();await writable.write(content);await writable.close()}
   status.textContent='Exported '+files.length+' files into '+built.id+'/';return;
  }
  if(window.JSZip){
   const zip=new JSZip();for(const [path,content] of files)zip.file(built.id+'/'+path,content);
   const blob=await zip.generateAsync({type:'blob'});const url=URL.createObjectURL(blob);const link=document.createElement('a');link.href=url;link.download=built.id+'.zip';link.click();setTimeout(()=>URL.revokeObjectURL(url),4000);
   status.textContent='Exported '+files.length+' files as '+built.id+'.zip';return;
  }
  status.textContent='Folder writing and ZIP library are unavailable in this browser.'
 }catch(e){if(e.name==='AbortError'){status.textContent='Export cancelled.';return}status.textContent='Export failed: '+e.message}
}
$('exportBtn').onclick=exportFolder;
loadPart();
})();