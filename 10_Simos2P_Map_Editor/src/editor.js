'use strict';
const $=id=>document.getElementById(id);
const $$=sel=>[...document.querySelectorAll(sel)];
const esc=escapeText;
const icon=n=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round">'+(ICONS[n]||ICONS.Activity)+'</svg>';
for(const el of $$('i[data-i]'))el.outerHTML=icon(el.dataset.i);
const bridge=window.chrome?.webview;
const send=(op,rest={})=>bridge.postMessage({op,...rest});
const cats=[...new Set(catalog.map(m=>m.group))];
const catIcons=['Droplet','Zap','Activity','SlidersHorizontal','Gauge','Thermometer','Waves','Layers'];
let file,ref='V5',other,trip,couldLoad=false,mode='grid',filter='all',mid='11EAC',selected=13*16+13,anchor=selected;
let openGroups=new Set(),fav=new Set(['11EAC','111BA','10C50','121D8','11950']),coords,coverage,frame=0,playing,timer,dragging=false,mouse3d=null,rot=-.65,tilt=.60,zoom=1,hotspots=[];
let testMode=false,busy=false,dirty=false;
let linked=null,linkError=false;
const M=()=>byId[mid],comp=()=>ref==='local'?linked.bytes:ref==='self'?file.base:ref==='other'?other.bytes:refs[ref];
const compName=()=>ref==='local'?linked.name:ref==='self'?'Při otevření':ref==='other'?other.name:refLabels[ref];
const A=(m=M())=>axes(file.bytes,m);
function toast(t,bad=false){
 clearTimeout(timer);const el=$('toast');el.hidden=false;el.classList.toggle('err',bad);el.textContent=t;
 timer=setTimeout(()=>el.hidden=true,bad?6200:3600)
}
function guard(fn){try{fn()}catch(e){if(testMode)throw e;toast(e.message||String(e),true)}}
function modal(title,html){
 stopPlay();$('modalTitle').textContent=title;$('content').innerHTML=html;if(!$('modal').open)$('modal').showModal();$('modal').scrollTop=0
}
function closeModal(){if($('modal').open)$('modal').close()}
function side(which){
 for(const id of ['left','right'])$(id).classList.toggle('open',id===which);
 $('shade').hidden=!which;
 if(which==='right')requestAnimationFrame(draw)
}
function choice(title,description,ok,fn){
 modal(title,'<p>'+esc(description)+'</p><div class="row"><button id="cancelAction">Zrušit</button><button class="primary" id="confirmAction">'+esc(ok)+'</button></div>');
 $('cancelAction').onclick=closeModal;$('confirmAction').onclick=()=>{closeModal();guard(fn)}
}
function openFile(bytes,name,journal,local=false){
 const candidate=new ImageFile(bytes,name,journal,local);
 const finish=()=>{
  stopPlay();closeModal();side(null);file=candidate;filter='all';$('search').value='';ref=file.id.key==='7014'&&diffCount(file.bytes,refs['7014'],byId['11EAC'])===0?'V5':'7014';
  if(file.id.sw==='7016')ref='7014';
  if(file.name==='V5')ref='7014';
  if(local){
   ref=file.id.key;filter='diff';
   const first=catalog.find(m=>diffCount(file.bytes,comp(),m));
   if(!first)filter='all';
   mid=first?.id||'11EAC';selected=anchor=mid==='11EAC'?221:Math.floor(M().len/2);
  }
  openGroups=new Set(fav.has(mid)?[]:[M().group]);mode=local?'diff':'grid';setList();refresh(true);
  if(file.journalError)toast('Historii nelze ověřit, načten pouze BIN.',true)
 };
 if(dirty)choice('Zahodit neuložené úpravy?','Načtením dalšího obrazu se zavřou změny v paměti. Původní soubor zůstane zachovaný.','Otevřít obraz',finish);
 else finish()
}
function library(){
 modal('Otevřít obraz','<p>Vestavěné obrazy se otevírají jako pracovní kopie. Verze se vybírá podle obsahu souboru.</p>'+
 refKeys.map(k=>'<button class="item" data-lib="'+k+'"><span>'+esc(refLabels[k])+'<small>'+byteText(refs[k],0x18000,7)+' · SW '+byteText(refs[k],0x1007f,4)+' · CRC '+hex(read(refs[k],CRC),4)+'</small></span>'+icon('ChevronRight')+'</button>').join('')+
 '<h3>Místní reference</h3>'+pinControls()+'<div class="row"><button id="browse">'+icon('FolderOpen')+'Otevřít vlastní BIN</button></div>');
 bindPinControls();
 for(const el of $$('[data-lib]'))el.onclick=()=>guard(()=>openFile(refs[el.dataset.lib],refLabels[el.dataset.lib]));
 $('browse').onclick=()=>{closeModal();send('open')}
}
function setList(){
 const opts={...refLabels,self:'Při otevření'};if(other)opts.other=other.name;
 if(linked&&!file.local)opts.local=linked.name+' · místní';
 $('ref').innerHTML=Object.entries(opts).map(([v,n])=>'<option value="'+v+'">'+esc(n)+'</option>').join('')+'<option value="+">＋ Jiný BIN…</option>';
 $('ref').value=ref
}
function renderList(scroll=false){
 const q=flat($('search').value.toLowerCase().trim().replace(/^0x/,''));
 let count=0,html='';
 $('partial').classList.toggle('on',filter==='partial');
 if(!q&&filter==='all'&&!openGroups.size&&fav.size){
  html+='<div class="quick"><span class="over">Rychlý výběr</span>';
  for(const id of fav){
   const m=byId[id];
   html+='<button class="mapLink '+(m.id===mid?'active':'')+'" data-map="'+m.id+'" title="'+esc(m.title)+'"><span class="mapname">'+m.title+'</span><small>'+m.id+'<i class="sep"></i>'+m.axes.map(a=>a[2]).join(' × ')+'<span class="grow"></span>'+(diffCount(file.bytes,file.base,m)?'<em></em>':'')+(!m.ok?'<span class="warn">'+icon('TriangleAlert')+'</span>':'')+icon('Star')+'</small></button>'
  }
  html+='</div>'
 }
 for(const [j,g] of cats.entries()){
  let list=catalog.filter(m=>m.group===g&&(!q||flat([m.id,m.title,m.group,m.role,m.calls,m.axes.map(a=>a[0]).join(' ')].join(' ').toLowerCase()).includes(q)));
  if(filter==='star')list=list.filter(m=>fav.has(m.id));
  if(filter==='partial')list=list.filter(m=>!m.ok);
  if(filter==='diff')list=list.filter(m=>diffCount(file.bytes,comp(),m)||!sameAxes(file.bytes,comp(),m));
  if(filter==='edit')list=list.filter(m=>diffCount(file.bytes,file.base,m));
  if(!list.length)continue;
  count+=list.length;
  const on=openGroups.has(g)||q||filter!=='all';
  html+='<button data-group="'+j+'" class="catHead '+(on?'expanded':'')+'">'+icon(catIcons[j])+'<span>'+g+'</span><small>'+list.length+'</small>'+icon(on?'ChevronDown':'ChevronRight')+'</button>';
  if(on)for(const m of list){
    const edited=diffCount(file.bytes,file.base,m);
    html+='<button class="mapLink '+(m.id===mid?'active':'')+'" data-map="'+m.id+'" title="'+esc(m.title+' · '+m.role)+'"><span class="mapname">'+m.title+'</span><small>'+m.id+'<i class="sep"></i>'+m.axes.map(a=>a[2]).join(' × ')+'<span class="grow"></span>'+(edited?'<em title="Upraveno"></em>':'')+(!m.ok?'<span class="warn">'+icon('TriangleAlert')+'</span>':'')+(fav.has(m.id)?icon('Star'):'')+'</small></button>'
  }
 }
 $('total').textContent=count;$('catalog').innerHTML=html||'<div class="empty">Žádná odpovídající mapa.</div>';
 for(const b of $$('[data-filter]'))b.classList.toggle('on',b.dataset.filter===filter);
 if(scroll)document.querySelector('.mapLink.active')?.scrollIntoView({block:'nearest'});
}
function setMap(id,index){
 if(!byId[id])return;stopPlay();mid=id;const m=M();
 selected=anchor=index??(id==='11EAC'?221:Math.floor(m.len/2));
 if(!fav.has(mid)||openGroups.size)openGroups.add(m.group);
 if(mode==='trip'&&!roadIds.has(id))mode='grid';
 if(mode==='diff'&&!sameAxes(file.bytes,comp(),m))mode='grid';
 side(null);resetCamera();refresh(true);
}
function range(){
 const c=M().cols, y1=Math.floor(anchor/c),y2=Math.floor(selected/c),x1=anchor%c,x2=selected%c,idx=[];
 for(let y=Math.min(y1,y2);y<=Math.max(y1,y2);y++)for(let x=Math.min(x1,x2);x<=Math.max(x1,x2);x++)idx.push(y*c+x);
 return idx
}
function mark(scroll=false){
 const list=range(),sel=new Set(list),m=M();
 if(mode!=='3d'){
   for(const c of $$('.cell')){
     const i=+c.dataset.cell;c.classList.toggle('chosen',sel.has(i));c.classList.toggle('focus',i===selected)
   }
   for(const c of $$('.axis[data-x]'))c.classList.toggle('mark',+c.dataset.x===selected%m.cols);
   for(const c of $$('.axis[data-y]'))c.classList.toggle('mark',+c.dataset.y===Math.floor(selected/m.cols));
   if(scroll)document.querySelector('.cell.focus')?.scrollIntoView({block:'nearest',inline:'nearest'})
 }
 renderDetail();draw()
}
function select(i,keep=false,scroll=false){
 if(!Number.isInteger(i)||i<0||i>=M().len)return;
 if(!keep)anchor=i;selected=i;mark(scroll)
}
function renderDetail(){
 const m=M(),idx=range(),i=selected,col=i%m.cols,row=Math.floor(i/m.cols),raw=value(file.bytes,m,i),v=value(comp(),m,i),locked=file.id.locked;
 $('location').textContent=idx.length>1?idx.length+' buněk':'0x'+hex(addr(m,i));
 const axisValue=(a,ix)=>fmt(a.labels[ix],6)+' '+a.unit;
 const data=coords.length===2?[[coords[0].unit==='ot/min'?'Otáčky':'Řádek',axisValue(coords[0],row)],[coords[1].unit==='kPa'?'Tlak v sání':'Sloupec',axisValue(coords[1],col)]]:[['Osa',axisValue(coords[0],col)]];
 data.push(['Hodnota',raw+' · 0x'+hex(raw,m.w*2)]);
 const compatible=sameAxes(file.bytes,comp(),m);
 $('detail').innerHTML=data.map(([n,w])=>'<div class="row"><span>'+n+'</span><b>'+w+'</b></div>').join('')+'<div class="row"><span>Rozdíl</span><strong>'+(compatible?signed(raw-v)+'  ('+deltaPct(raw,v)+')':'různé osy')+'</strong></div>';
 $('pos').textContent='0x'+hex(addr(m,i))+'   ·   '+(idx.length>1?idx.length+' buněk':raw+' raw')+'   ·   '+m.w*8+' bit';
 $('method').value='set';$('amount').value=idx.length>1?'':raw;$('amount').placeholder=idx.length>1?'Více hodnot':'';
 $('valueLabel').textContent=idx.length>1?'Výběr · '+idx.length:'Hodnota RAW';
 for(const e of $$('#edit button,#edit input,#edit select'))e.disabled=locked;
 $('revert').disabled=locked||idx.every(j=>value(file.base,m,j)===value(file.bytes,m,j));
 const items=[...refKeys,...(other?['other']:[])].map((k,j)=>{
    const b=k==='other'?other.bytes:refs[k];
    return {k,v:value(b,m,i),ok:sameAxes(file.bytes,b,m),label:k==='other'?other.name:refLabels[k],color:['#879ab1','#a6b0d7','#649cfd','#54dfc2','#f6af65','#df92d9'][j]}
 });
 if(linked&&!file.local)items.push({k:'local',v:value(linked.bytes,m,i),ok:sameAxes(file.bytes,linked.bytes,m),label:linked.name,color:'#ec95a9'});
 const max=Math.max(1,...items.filter(x=>x.ok).map(x=>x.v));
 $('bars').innerHTML=items.map(o=>'<button data-cmp="'+o.k+'" class="'+(ref===o.k?'sel':'')+'" title="'+esc(o.label+(o.ok?' · zobrazit rozdíly':' · jiné uzly osy'))+'"><span>'+esc(o.label)+'</span><span class="track"><i style="--tone:'+o.color+';width:'+(o.ok?100*o.v/max:0)+'%"></i></span><b>'+(o.ok?o.v:'—')+'</b></button>').join('');
 $('viewTitle').textContent=mode==='3d'?'Náhled 2D':'Náhled 3D'
}
function renderStatus(){
 const count=file.changed(),id=file.id;
 dirty=count>0;
 $('filename').textContent=file.name;$('filename').title=file.name;
 $('rom').textContent=id.model+'  /  '+id.sw;
 const stored=read(file.saved,CRC),calc=crc(file.bytes),bad=id.computed!==stored;
 $('crc').textContent='CRC '+hex(calc,4)+(bad?' · neshoda':dirty?' · návrh':' ✓');
 $('crc').className=bad?'warn':dirty?'':'teal';
 $('unsaved').textContent=id.locked?'Pouze čtení':count?'Změněné buňky: '+count:'Bez změn';
 $('unsaved').className=count||id.locked?'warn':'';
 $('undo').disabled=!file.index||id.locked;$('redo').disabled=file.index===file.actions.length||id.locked;
 $('save').disabled=id.locked||busy;$('xdf').disabled=id.locked||busy;
 send('dirty',{value:dirty})
}
function refresh(scroll=false){
 stopPlay();
 const m=M();coords=A(m);
 coverage=mode==='trip'?footprint(trip,file.bytes,m):null;
 $('title').textContent=m.title;$('address').textContent='0x'+m.id;
 $('breadcrumb').textContent='Mapy   /   '+m.group;
 $('fav').innerHTML=icon('Star');$('fav').classList.toggle('teal',fav.has(mid));$('fav').querySelector('svg').style.fill=fav.has(mid)?'currentColor':'none';
 $('meta').innerHTML='<span>'+m.axes.map(a=>a[2]).join(' × ')+'</span><span>'+(m.w===2?'U16 LE':'U8')+'</span><span>'+(m.discrete?'Diskrétní':'Interpolace')+'</span><span class="'+(m.ok?'teal':'warn')+'" title="Stav důkazů pro funkci sériové 4326">'+icon(m.ok?'CircleCheck':'TriangleAlert')+(m.ok?'Ověřeno · 4326':'Částečně doloženo')+'</span>';
 let info=[];
 if(file.local||ref==='local'){
   const id=file.local?file.id:linked.id;
   info.push('Místní BIN · pouze čtení · '+id.model+' / '+id.sw+' · '+fmt(id.different)+' B mimo tabulky a CRC.');
 }
 if(file.id.locked&&!file.local)info.push('Pouze čtení · '+fmt(file.id.different)+' rozdílných bajtů mimo podporované tabulky a CRC.');
 $('linkedTitle').textContent=linked?linked.name:'Místní BIN';
 $('linked').classList.toggle('attached',!!linked);
 $('linked').title=linked?'Zobrazit místní BIN · '+linked.name:'Připnout soukromý BIN';
 $('proof').hidden=m.ok;
 $('proof').textContent=m.ok?'':'Chybí důkaz · '+gaps[mid][1]+'  ›';
 if(file.id.stored!==file.id.computed)info.push('CRC na vstupu nesouhlasí. Zkontroluj původ obrazu.');
 if(!sameAxes(file.bytes,comp(),m))info.push('Reference má jiné uzly osy. Rozdíl buněk je vypnutý.');
 if(mode==='diff'&&!sameAxes(file.bytes,comp(),m))mode='grid';
 $('notice').textContent=info.join(' ');
 for(const b of $$('[data-view]'))b.classList.toggle('on',b.dataset.view===mode);
 $('ref').value=ref;renderList(scroll);renderStatus();renderTable();renderDetail();renderTrip();requestAnimationFrame(draw)
}
const palette=['#253f82','#2562b2','#258ab2','#24aca5','#66c691','#b0d37a','#e8c863','#f09950','#ee7058'];
const diverge=['#437ed9','#213148','#f19b54'],roadColors=['#1b2b40','#215b72','#177e87','#20b9a2','#f4e188'];
function color(t,pal=palette){
 const u=Math.max(0,Math.min(1,t))*(pal.length-1),a=Math.min(pal.length-2,Math.floor(u)),f=u-a;
 const v=[1,3,5].map(i=>Math.round(parseInt(pal[a].slice(i,i+2),16)*(1-f)+parseInt(pal[a+1].slice(i,i+2),16)*f));
 return ['rgb('+v.join(',')+')',v[0]*.28+v[1]*.6+v[2]*.12>135?'#061b27':'#f3f9ff']
}
function rawValues(b,m){return Array.from({length:m.len},(_,i)=>value(b,m,i))}
function renderTable(){
 const m=M(),ax=coords,col=ax.at(-1),row=ax.length===2?ax[0]:null,is3=mode==='3d',dif=mode==='diff',road=mode==='trip'&&coverage,match=sameAxes(file.bytes,comp(),m);
 const vals=rawValues(file.bytes,m),diff=vals.map((v,i)=>v-value(comp(),m,i));
 const min=Math.min(...vals),max=Math.max(...vals),amax=Math.max(...diff.map(Math.abs)),colors=dif?diverge:road?roadColors:palette;
 const num=diff.filter(v=>v!==0).length;
 $('table').hidden=is3;$('surface').hidden=!is3;$('curve')?.remove();
 const t=$('table');t.innerHTML='';
 $('axisTop').innerHTML='<span>'+(row?'↓ <b>'+row.unit+'</b>　':'')+'→ <b>'+col.unit+'</b></span>'+
  (is3?'<button class="plain" id="resetCam">'+icon('RotateCcw')+'Výchozí pohled</button>':dif?'<span>'+num+' rozdílů · aktuální − '+esc(compName())+'</span>':road?'<span>Pokryto '+road.total+' / '+m.len+'</span>':'<span>'+m.len+' hodnot · RAW</span>');
 if(!is3){
  t.className=row?'':'single';
  const dim='repeat('+m.cols+',minmax('+(m.w===2?37:30)+'px,1fr))';
  t.style.gridTemplateColumns=row?'minmax(48px,auto) '+dim:dim;
  t.style.gridTemplateRows='minmax(21px,0.84fr) repeat('+m.rows+',minmax(16px,1fr))';
  let s=row?'<div class="axis x y corner">↓ ∕ →</div>':'';
  s+=col.labels.map((n,i)=>'<div class="axis x" data-x="'+i+'" title="'+n+' '+col.unit+'">'+fmt(n,4)+'</div>').join('');
  const chosen=new Set(range()),here=road?new Set(coverage.at(trip.data[frame])):new Set();
  for(let i=0;i<m.len;i++){
   const x=i%m.cols,y=Math.floor(i/m.cols);
   if(row&&!x)s+='<div class="axis y" data-y="'+y+'">'+fmt(row.labels[y],4)+'</div>';
   const v=vals[i],d=diff[i],hits=road?road.hits[i]:0;
   const pc=dif?.5+d/(2*(amax||1)):road?Math.log1p(hits)/Math.log1p(road.peak||1):max===min?.48:(v-min)/(max-min);
   const [bg,ink]=color(pc,colors),dirtyCell=v!==value(file.base,m,i);
   const txt=dif?(d?signed(d):'·'):road?(hits||'·'):v;
   const tip='0x'+hex(addr(m,i))+'   ·   '+v+' raw'+(match?'   ·   Δ '+signed(d)+' vs '+compName():'')+(road?'   ·   '+hits+' vzorků':'');
   s+='<div class="cell'+(chosen.has(i)?' chosen':'')+(selected===i?' focus':'')+(dirtyCell?' modified':'')+(here.has(i)?' now':'')+'" data-cell="'+i+'" title="'+esc(tip)+'" style="background:'+bg+';color:'+ink+'">'+txt+'</div>';
  }
  t.innerHTML=s;
  if(!row)t.insertAdjacentHTML('afterend','<canvas id="curve"></canvas>');
  for(const a of $$('.axis[data-x]'))a.classList.toggle('mark',+a.dataset.x===selected%m.cols);
  for(const a of $$('.axis[data-y]'))a.classList.toggle('mark',+a.dataset.y===Math.floor(selected/m.cols))
 }else $('resetCam').onclick=()=>{resetCamera();draw()};
 const lower=dif?-amax:road?0:min,upper=dif?amax:road?road.peak:max;
 $('legend').innerHTML='<div class="legendScale">'+lower+'<span class="scale" style="background:linear-gradient(90deg,'+colors.join(',')+')"></span>'+upper+'</div><span>'+(is3?'Tažením otáčej · kolečkem přibliž':road?'Počet vzorků · log. barvy':dif?'Δ RAW  ·  tečka = shoda':match?'Rozdíly proti '+esc(compName())+'  ·  <b>'+num+' / '+m.len+'</b>':'Hodnoty RAW')+'</span>';
 $('note').textContent=mid==='111BA'?'Interní povel. Absolutní úhel před HÚ není ověřen.':road?'Zvýraznění ukazuje možné uzly, aktivace mapy není známá.':'Dvojklik upraví hodnotu · Shift pro rozsah · Ctrl+C / V';
 $('importTrip').title=trip?trip.name:'ZIP nebo CSV z FeliciaDiag'
}
function canvas(el){
 const w=el.clientWidth,h=el.clientHeight;
 if(!w||!h)return null;
 const d=Math.min(2,window.devicePixelRatio||1);el.width=Math.round(w*d);el.height=Math.round(h*d);
 const c=el.getContext('2d');c.scale(d,d);c.lineJoin='round';c.lineCap='round';
 function path(pts,stroke,width=1,fill=''){
   c.beginPath();for(const [i,p] of pts.entries())if(!i)c.moveTo(...p);else c.lineTo(...p);
   if(fill){c.closePath();c.fillStyle=fill;c.fill()}
   if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke()}
 }
 function label(t,p,align='center',ink='#a6bbce'){
   c.fillStyle=ink;c.font=(w<500?10:12)+'px Consolas, monospace';c.textAlign=align;c.textBaseline='middle';c.fillText(String(t),...p)
 }
 function dot(p,r=5){c.beginPath();c.arc(...p,r,0,Math.PI*2);c.fillStyle='#111f32';c.fill();c.strokeStyle='#fff';c.lineWidth=2;c.stroke()}
 return {c,w,h,path,label,dot}
}
function plot3(el,small=false){
 const target=canvas(el);if(!target)return;
 const {c,w,h,path,label,dot}=target;
 const m=M(),vals=rawValues(file.bytes,m),min=Math.min(...vals),max=Math.max(...vals),flatMap=min===max;
 const level=i=>flatMap?.36:(vals[i]-min)/(max-min);
 const theta=small?-.70:rot,phi=small?.66:tilt,co=Math.cos(theta),si=Math.sin(theta);
 const hgt=m.rows===1?.58:.76;const depth=m.rows===1?.76:1.75,dx=2.1,ax=coords.at(-1),ay=coords[0];
 function project(x,y,z){
   const u=(x-.5)*dx,v=(.5-y)*depth;
   const d=u*si+v*co;
   return [co*u-si*v,d*Math.sin(phi)-z*hgt*Math.cos(phi),d*Math.cos(phi)+z*hgt*Math.sin(phi)]
 }
 const corners=[];for(const x of [0,1])for(const y of [0,1])for(const z of [0,1])corners.push(project(x,y,z));
 const l=Math.min(...corners.map(p=>p[0])),r=Math.max(...corners.map(p=>p[0])),t=Math.min(...corners.map(p=>p[1])),b=Math.max(...corners.map(p=>p[1]));
 const k=Math.min((w-(small?8:w<440?88:132))/(r-l),(h-(small?5:95))/(b-t))*(small?1:zoom);
 const pt=(x,y,z=0)=>{const a=project(x,y,z);return [w*.5+k*(a[0]-(r+l)/2),h*.5+k*(a[1]-(t+b)/2)]};
 for(let i=0;i<=(small?6:10);i++){
   const j=i/(small?6:10);
   path([pt(j,0),pt(j,1)],'#2b394a');path([pt(0,j),pt(1,j)],'#2b394a')
 }
 const points=[],patches=[],ny=Math.max(2,m.rows);
 const grid=(x,y)=>points[y*m.cols+x];
 for(let y=0;y<ny;y++)for(let x=0;x<m.cols;x++){
   const i=(m.rows===1?0:y*m.cols)+x,j=x/(m.cols-1),o=y/(ny-1),z=level(i);
   points.push({p:pt(j,o,z),z,dep:project(j,o,z)[2],i})
 }
 for(let y=0;y<ny-1;y++)for(let x=0;x<m.cols-1;x++){
   const face=[grid(x,y),grid(x+1,y),grid(x+1,y+1),grid(x,y+1)];
   patches.push({face,d:face.reduce((s,p)=>s+p.dep,0)})
 }
 patches.sort((a,b)=>a.d-b.d);
 if(!small){
   let farY=co>0?1:0,farX=si<0?1:0;
   for(let j=0;j<=4;j++){
     const a=j/4;
     path([pt(1-farX,farY,a),pt(farX,farY,a),pt(farX,1-farY,a)],'#283748',1);
     if((!flatMap||j===0)&&j>0&&Math.cos(phi)*hgt*k>66){
       const p=pt(1-farX,farY,a),left=p[0]<w/2;
       label(Math.round(min+a*(max-min)),[p[0]+(left?-8:8),p[1]],left?'right':'left')
     }
   }
   for(const [x,y] of [[0,0],[1,0],[1,1],[0,1]])path([pt(x,y),pt(x,y,level(grid(x*(m.cols-1),y*(ny-1)).i))],'#415769');
   const ticks=(arr,maxcount)=>arr.map((v,i)=>[i/(arr.length-1),v]).filter((a,i)=>i===0||i===arr.length-1||(i%Math.ceil(arr.length/maxcount)===0&&i<arr.length-2));
   if(Math.abs(co)>.28)for(const [x,v] of ticks(ax.labels,w>510?6:3))label(fmt(v,4),pt(x,farY?-.10:1.10));
   if(m.rows>1&&Math.abs(si)>.25)for(const [y,v] of ticks(ay.labels,w>510?5:3))label(fmt(v,4),pt(farX?-.10:1.10,y));
 }
 for(const face of patches){
   const f=face.face;
   const grad=c.createLinearGradient(...f[0].p,...f[2].p);
   grad.addColorStop(0,color(f[0].z)[0]);grad.addColorStop(.5,color(f.reduce((s,p)=>s+p.z,0)/4)[0]);grad.addColorStop(1,color(f[2].z)[0]);
   path(f.map(x=>x.p),small?'#0c182b99':'#101d2cb5',small?.7:1.1,grad)
 }
 const sp=points.find(p=>p.i===selected);
 if(!small){
   hotspots=points;
   if(m.rows===1)path([sp.p,points[sp.i+m.cols].p],'#ffffff',2);
   const v=sp.p;dot(v);
   const u=Math.max(37,Math.min(w-37,v[0])),o=Math.max(15,v[1]-28);
   c.fillStyle='#081321';c.beginPath();c.roundRect(u-34,o-12,68,24,5);c.fill();label(vals[selected], [u,o],'center','#69eed1')
 }else dot(sp.p,3)
}
function curve(el){
 const target=canvas(el);if(!target)return;
 const {w,h,path,label,dot}=target,m=M(),a=rawValues(file.bytes,m),b=sameAxes(file.bytes,comp(),m)?rawValues(comp(),m):[];
 const lo=Math.min(...a,...b),hi=Math.max(...a,...b);
 const x=i=>52+(w-75)*i/(a.length-1),y=v=>hi===lo?h/2:20+(h-53)*(hi-v)/(hi-lo);
 for(let i=0;i<=4;i++){const v=lo+i*(hi-lo)/4;path([[45,y(v)],[w-10,y(v)]],'#2b394a');label(fmt(v,1),[40,y(v)],'right')}
 if(sameAxes(file.bytes,comp(),m))path(b.map((v,i)=>[x(i),y(v)]),'#f5b96e',2);
 path(a.map((v,i)=>[x(i),y(v)]),'#57e7c7',2);
 for(let i=0;i<a.length;i++){dot([x(i),y(a[i])],i===selected?6:2);if(i%Math.ceil(a.length*52/w)===0)label(fmt(coords[0].labels[i],3),[x(i),h-12])}
 el.onclick=e=>select(Math.round((e.offsetX-52)/(w-75)*(a.length-1)));
}
function draw(){
 if(!file)return;
 if(mode==='3d'){
   plot3($('surface'));
   const cv=canvas($('mini'));if(!cv)return;
   const m=M(),v=rawValues(file.bytes,m),lo=Math.min(...v),hi=Math.max(...v),cw=cv.w/m.cols,ch=Math.min(50,cv.h/m.rows);
   v.forEach((q,i)=>{cv.c.fillStyle=color(hi===lo?.48:(q-lo)/(hi-lo))[0];const x=i%m.cols*cw,y=(cv.h-m.rows*ch)/2+Math.floor(i/m.cols)*ch;cv.c.fillRect(x,y,cw-1,ch-1);if(i===selected){cv.c.strokeStyle='#fff';cv.c.strokeRect(x,y,cw-1,ch-1)}})
 }else{
    plot3($('mini'),true);if($('curve'))curve($('curve'))
 }
}
function resetCamera(){rot=-.65;tilt=.60;zoom=1}
const plane=$('surface');
plane.onpointerdown=e=>{plane.setPointerCapture(e.pointerId);mouse3d={x:e.clientX,y:e.clientY,rot,tilt}};
plane.onpointermove=e=>{if(mouse3d){rot=mouse3d.rot+(e.clientX-mouse3d.x)*.012;tilt=Math.max(.16,Math.min(1.48,mouse3d.tilt+(e.clientY-mouse3d.y)*.009));draw()}};
plane.onpointerup=e=>{
 if(mouse3d&&Math.hypot(e.clientX-mouse3d.x,e.clientY-mouse3d.y)<5){
   const dist=a=>Math.hypot(e.offsetX-a.p[0],e.offsetY-a.p[1]);
   const p=hotspots.slice().sort((a,b)=>dist(a)-dist(b))[0];if(p&&dist(p)<34)select(p.i,e.shiftKey)
 }
 mouse3d=null
};
plane.onpointercancel=()=>mouse3d=null;
plane.onwheel=e=>{e.preventDefault();zoom=Math.max(.55,Math.min(2.4,zoom*(e.deltaY>0?.92:1.09)));draw()};
plane.ondblclick=()=>{resetCamera();draw()};
function revealCell(i){
 select(i);if(innerWidth<=925)side('right');$('amount').focus();$('amount').select()
}
function submit(changes,label){
 if(file.apply(changes,label,mid)){
   refresh();toast(label+' · '+changes.length+' '+(changes.length===1?'buňka':'buněk'));
   if(innerWidth>925)$('stage').focus({preventScroll:true})
 }else toast('Hodnota se nezměnila.')
}
function apply(){
 const text=$('amount').value.trim().replace(',','.'),v=Number(text),op=$('method').value;
 if(!/^[+-]?\d+(\.\d+)?$/.test(text)||!Number.isFinite(v)||op!=='percent'&&!Number.isInteger(v))throw Error('Zadej číslo. Pro hodnoty RAW použij celé číslo.');
 const changes=range().map(i=>{let old=value(file.bytes,M(),i);return [i,op==='set'?v:op==='add'?old+v:Math.round(old*(100+v)/100)]});
 submit(changes,op==='set'?'Nastaveno na '+v:op==='add'?'Posun '+signed(v):'Změna '+signed(v)+' %')
}
function nudge(k){submit(range().map(i=>[i,value(file.bytes,M(),i)+k]),'Posun '+signed(k))}
function restore(){submit(range().map(i=>[i,value(file.base,M(),i)]),'Vráceno na původní hodnoty')}
function timeStep(redo){
 const op=redo?file.redo():file.undo();
 if(op){setMap(op.map,op.cells[0][0]);toast((redo?'Znovu · ':'Zpět · ')+op.label)}
}
function copy(){
 if(file.local)throw Error('Kopírování ze soukromé reference je vypnuté.');
 const m=M(),list=range(),width=Math.abs(anchor%m.cols-selected%m.cols)+1;
 const text=list.map((i,k)=>(k?k%width?'\t':'\r\n':'')+value(file.bytes,m,i)).join('');
 send('copy',{text});toast('Zkopírováno '+list.length+' hodnot')
}
function paste(text){
 const m=M(),rows=text.trim().split(/\r?\n/).map(x=>x.trim().split(/[\t ;,]+/));
 if(rows.some(r=>r.length!==rows[0].length||r.some(x=>!/^\d+$/.test(x))))throw Error('Vlož obdélník celých čísel oddělených tabulátory.');
 const list=range(),start=list[0],changes=[];
 if(rows.length*rows[0].length===1)for(const i of list)changes.push([i,Number(rows[0][0])]);
 else{
   if(start%m.cols+rows[0].length>m.cols||Math.floor(start/m.cols)+rows.length>m.rows)throw Error('Blok se do mapy nevejde.');
   rows.forEach((r,y)=>r.forEach((v,x)=>changes.push([start+y*m.cols+x,Number(v)])))
 }
 submit(changes,'Vloženo ze schránky')
}
function historyView(){
 let html='<p>Každý krok lze vrátit pomocí Ctrl+Z a obnovit pomocí Ctrl+Y. Změny se ukládají vedle nové kopie BIN do .history.json.</p>';
 if(!file.actions.length)html+='<p>Zatím tu nejsou žádné úpravy.</p>';
 file.actions.forEach((e,i)=>{
    const m=byId[e.map];
    html+='<details><summary class="'+(i>=file.index?'dim':'')+'">'+(i>=file.index?'Vráceno · ':'')+m.id+' &nbsp; '+esc(e.label)+' · '+e.cells.length+'</summary><small>'+esc(new Date(e.time).toLocaleString('cs-CZ'))+'</small><pre>'+e.cells.map(([x,a,b])=>'0x'+hex(addr(m,x))+'   '+a+' → '+b).join('\n')+'</pre><button data-jump="'+i+'">Ukázat v mapě</button></details>'
 });
 html+='<div class="row"><button id="back" '+($('undo').disabled?'disabled':'')+'>Zpět</button><button id="forward" '+($('redo').disabled?'disabled':'')+'>Znovu</button></div>';
 modal('Historie úprav · '+file.index,html);
 $('back').onclick=()=>{timeStep(false);historyView()};$('forward').onclick=()=>{timeStep(true);historyView()};
 for(const el of $$('[data-jump]'))el.onclick=()=>{const a=file.actions[+el.dataset.jump];closeModal();setMap(a.map,a.cells[0][0])}
}
const gapGroups=['Mechanická reference','Navazující účinek','Aktivace větve','Alternativní sada klapky'];
const gaps={
 '111BA':[0,'Chybí nezávislé přiřazení hrany G28 k horní úvrati 136M.'],
 '10D24':[1,'Ve Felicii pravděpodobně nevyužito. Chybí zdroj rychlosti, volání a čtenář F690.'],
 '10D29':[1,'Neznáme funkci, která využije uloženou hodnotu E2CE.'],
 '10D31':[1,'Další účinek FD30.0 po doběhu časovače není doložen.'],
 '10D71':[2,'Není doložen dosažitelný zdroj FD1A.2 pro náhradní povel zážehu.'],
 '125DA':[2,'Není doložen dosažitelný zdroj FD1A.2 při návratu dávky.'],
 '10FA8':[2,'V sérii jsou testy tlaku pro tuto větev nesplnitelné.'],
 '11406':[2,'Chybí dostupná cesta k nastavení FD42.5 přes FD1A.3 nebo jiný zdroj.'],
 '11514':[3,'Neprokázaný výběr FD18.15 pro hodnotu E08C.'],
 '11488':[3,'Neprokázaný výběr FD18.15 pro hodnotu E08E.'],
 '118F0':[3,'Neprokázaný výběr FD18.15 pro hodnotu E092.'],
 '10E76':[3,'Neprokázaný výběr FD18.15 pro rezervu E0A0.']
};
function research(){
 const open=catalog.filter(m=>!m.ok);
 const changed=open.filter(m=>sameAxes(file.bytes,comp(),m)&&diffCount(file.bytes,comp(),m));
 let text='<p>Ze 184 tabulek známe u 172 softwarovou funkci pro 4326. U těchto 12 známe adresu i rozměry. Volbou řádku otevřeš příslušnou mapu.</p>'+
 '<p><b>'+esc(file.name)+'</b> vůči <b>'+esc(compName())+'</b> · odlišné hodnoty u '+changed.length+' z 12 tabulek. Rozdíl neprokazuje použití za jízdy.</p>';
 gapGroups.forEach((g,j)=>{
  text+='<h3>'+g+'</h3>';
  for(const id of ['111BA','10D24','10D29','10D31','10D71','125DA','10FA8','11406','11514','11488','118F0','10E76']){
   const [ix,note]=gaps[id];
   if(ix!==j)continue;
   const m=byId[id],num=diffCount(file.bytes,comp(),m);
   text+='<button class="item gapItem" data-gap="'+id+'"><span><code>'+id+'</code> &nbsp; '+esc(m.title)+'<small>'+esc(note)+'</small></span><span class="'+(num?'teal':'dim')+'">'+(num?'Δ '+num:'=')+'</span></button>';
  }
 });
 modal('12 otevřených adres',text);
 for(const el of $$('[data-gap]'))el.onclick=()=>{
  closeModal();filter='partial';$('search').value='';mode='grid';setMap(el.dataset.gap);
 };
}
function useLocal(asMain=true){
 if(!linked)throw Error('Místní odkaz není dostupný. Vyber soubor znovu.');
 closeModal();
 if(asMain){openFile(linked.bytes,linked.name,null,true);return}
 if(file.local)throw Error('Nejdřív otevři jiný hlavní obraz.');
 ref='local';setList();refresh();changeView('diff')
}
function pinControls(){
 const primary=linked?'<button class="item" id="localOpen"><span>'+esc(linked.name)+'<small>'+linked.id.model+' / '+linked.id.sw+' · zobrazit rozdíly proti sérii</small></span>'+icon('Eye')+'</button>':'';
 return primary+(linkError?'<p class="warn">Soubor chybí, změnil se nebo neprošel kontrolou. Vyber ho znovu.</p>':'')+
 '<p>Soukromý BIN můžeš prohlížet a porovnat. Zůstává na svém místě. Tento počítač si uloží jen cestu, název a kontrolní otisk.</p>'+
 '<div class="row"><button id="pickPin">'+icon('FileUp')+(linked||linkError?'Změnit soubor':'Připnout BIN')+'</button>'+
 (linked||linkError?'<button id="forgetPin">Odpojit odkaz</button>':'')+'</div>'
}
function bindPinControls(){
 if($('localOpen'))bind('localOpen',()=>useLocal(true));
 bind('pickPin',()=>{closeModal();send('pickPin')});
 if($('forgetPin'))bind('forgetPin',()=>choice('Odpojit místní referenci?','Odstraní se pouze odkaz z nastavení aplikace. Soubor BIN zůstane beze změny.','Odpojit',()=>send('unpin')))
}
function managePin(){modal('Místní reference',pinControls());bindPinControls()}
function inspectPin(m){
 const b=b64decode(m.bytes),probe=privateReference(b,'BIN');
 const id=probe.id;
 modal('Připnout místní BIN','<p>'+id.model+' / '+id.sw+' · CRC '+hex(id.stored,4)+' · pouze pro čtení</p><p>'+id.different+' odlišných bajtů mimo tabulky a CRC vůči '+esc(refLabels[id.key])+'. Ověř původ souboru.</p><label for="pinName">Název v editoru</label><input id="pinName" maxlength="32" autocomplete="off"><div class="row"><button class="primary" id="pinConfirm">Připnout</button></div>');
 $('pinName').value=m.name.slice(0,32);
 bind('pinConfirm',()=>{const name=$('pinName').value.trim();if(!name){$('pinName').focus();return}closeModal();send('pin',{name})});
 if(testMode) $('pinConfirm').click()
}
function updatePin(item,error=false){
 const wasLocal=file.local;
 linked=item;linkError=error;
 if(ref==='local')ref=file.id.key;
 if(item&&other&&sameImage(item.bytes,other.bytes)){if(ref==='other')ref=file.id.key;other=null}
 if(item&&!dirty&&sameImage(item.bytes,file.bytes)){
   openFile(item.bytes,item.name,null,true)
 }else if(wasLocal){
   const key=file.id.key;
   openFile(refs[key],refLabels[key])
 }else{setList();refresh()}
 if(error)toast('Místní BIN není dostupný nebo neprošel kontrolou. Zkontroluj odkaz v knihovně.',true)
}
function transferReference(){
 if(ref==='local'||file.id.locked||!sameAxes(file.bytes,comp(),M()))throw Error('Tuto referenci nelze přenést.');
 submit(range().map(j=>[j,value(comp(),M(),j)]),'Převzato z '+compName())
}
function mapInfo(){
 const m=M();
 const meta=[['Funkce',m.role],['Osy · '+m.axes.map(a=>a[0]).join(' / '),m.axisInfo],['Hodnota a převod',m.conversion],['Podmínky a korekce',m.condition],['Volání ve firmwaru',m.calls],['Co chybí',m.missing]];
 modal(m.id+' · '+m.title,'<p class="'+(m.ok?'teal':'warn')+'">'+(m.ok?'Ověřená softwarová funkce pro referenci 4326':'Částečně podloženo pro 4326')+'</p>'+
 meta.filter(x=>x[1]).map(([a,b])=>'<h3>'+a+'</h3><p>'+esc(b)+'</p>').join('')+'<p>Úpravy probíhají v uložených číslech RAW. Osy jsou jen pro čtení. Důkaz o funkci mapy nepotvrzuje bezpečnost upravených hodnot.</p>')
}
function howto(){
 modal('Simos 2P Map Editor · 1.1','<h3>Otevřené adresy</h3><p>Tlačítko <b>12 adres</b> zobrazí chybějící důkaz a počet odlišných buněk pro každý otevřený případ. Kliknutím na řádek přejdeš do mapy.</p><h3>Místní BIN</h3><p>Připni jeden vlastní obraz pouze pro čtení. Horní tlačítko s jeho názvem ukáže rozdíl vůči odpovídající sérii. Pro změnu nebo odpojení odkazu otevři knihovnu vlevo nahoře. Připnutý soubor není zahrnut do exportu nebo historie jiného obrazu.</p><h3>Pracovní kopie</h3><p>Vlevo nahoře vyber jednu z pěti referencí nebo otevři vlastní obraz o velikosti 128 KiB. Podporované profily jsou 5WP4326 / 7014, 5WP4329 / 7016 a známé rozložení 5WP4352 / 7014 pro 047906030N. Změny mimo katalog znamenají jen čtení.</p><h3>Výběr a změny</h3><p>Táhni myší nebo drž Shift a vyber obdélník. Dvojklik nebo Enter otevře číselné pole. Posun se zadává v RAW, u změny v % se výsledek zaokrouhluje na celé kroky. Ctrl+C a Ctrl+V přenášejí hodnoty, Ctrl+A vybere celou mapu. Zlatý roh značí úpravu vůči začátku historie.</p><h3>Porovnání a jízda</h3><p>Rozdíl je aktuální hodnota minus reference. Jízda promítá společné vzorky otáček a MAP na vhodné osy. Číslo v buňce je počet možných zásahů do uzlu. Neprokazuje, že jej ECU opravdu použila.</p><h3>Klávesnice</h3><p>1–4 přepíná pohledy, / hledá, F1 otevře průvodce, Ctrl+O načte soubor, Ctrl+S uloží kopii a Ctrl+H zobrazí historii.</p><h3>Ověření</h3><p>172 z 184 adres má doloženou softwarovou funkci pro sérii 4326. Trojúhelník označuje chybějící důkaz. Hodnoty 111BA nejsou stupně před HÚ. CRC pokrývá kalibrační blok, nikoli celý obsah. Editor neprogramuje čip a nepotvrzuje vhodnost změn pro motor.</p>')
}
function stopPlay(){clearInterval(playing);playing=null;if($('play'))$('play').innerHTML=icon('Play')}
function pickTrip(){
 modal('Načíst skutečnou jízdu','<p>Vyber ZIP z FeliciaDiag, jeho prubeh.csv, casovani_018.csv, Mereni.csv nebo CSV s poli rpm a map_kPa. Editor použije otáčky a absolutní tlak ze stejné odpovědi. Pro jízdní překryv vynechá vzorky pod 600 ot/min včetně doběhu motoru.</p>'+
 (couldLoad?'<button class="item" id="mine"><span>Jízda z 21. 12. 2026<small>Soukromý záznam v tomto projektu · SW 7016</small></span>'+icon('Route')+'</button>':'')+
 '<button class="item" id="tripBrowse"><span>Vybrat vlastní záznam<small>ZIP / CSV · zůstává na tomto počítači</small></span>'+icon('FolderOpen')+'</button>'+
 '<p>U map bez odpovídajících os se otevře základní dávka vstřiku. Záznam slouží jen jako překryv. Číslo SW v autě se může lišit od otevřeného souboru.</p>');
 $('tripBrowse').onclick=()=>{closeModal();send('trip')};if($('mine'))$('mine').onclick=()=>{closeModal();send('personal')}
}
function changeView(v){
 stopPlay();
 if(v==='trip'&&!trip){pickTrip();return}
 if(v==='trip'&&!roadIds.has(mid)){toast('Tato mapa potřebuje další signály. Zobrazuji otáčky a MAP na 11EAC.');setMap('11EAC')}
 if(v==='diff'&&!sameAxes(file.bytes,comp(),M())){toast('Různé osy. Vyber jinou referenci.',true);return}
 mode=v;side(null);refresh()
}
function renderTrip(){
 const bar=$('tripBar');bar.hidden=mode!=='trip'||!coverage;
 if(bar.hidden)return;
 bar.innerHTML='<div class="row"><button id="play" title="Přehrát vzorky">'+icon('Play')+'</button><button id="prev" title="Zpět">'+icon('ChevronLeft')+'</button><input id="frame" aria-label="Vzorek jízdy" type="range" min="0" max="'+(trip.data.length-1)+'" value="'+frame+'"><button id="next" title="Další">'+icon('ChevronRight')+'</button><button id="remove" title="Zavřít jízdu">'+icon('X')+'</button></div><p id="frameInfo"></p>';
 $('frame').oninput=e=>{stopPlay();showFrame(+e.target.value)};
 $('prev').onclick=()=>{stopPlay();showFrame(frame-1)};$('next').onclick=()=>{stopPlay();showFrame(frame+1)};
 $('remove').onclick=()=>{trip=null;frame=0;changeView('grid')};
 $('play').onclick=()=>{
    if(playing){stopPlay();return}
    if(frame===trip.data.length-1)showFrame(0);
    $('play').innerHTML=icon('Pause');
    playing=setInterval(()=>{if(frame<trip.data.length-1)showFrame(frame+1);else stopPlay()},140)
 };
 showFrame(frame)
}
function showFrame(n){
 frame=Math.max(0,Math.min(trip.data.length-1,n));const s=trip.data[frame];
 $('frame').value=frame;
 const here=coverage.at(s);
 for(const el of $$('.cell.now'))el.classList.remove('now');
 for(const i of here)document.querySelector('[data-cell="'+i+'"]')?.classList.add('now');
 $('frameInfo').textContent='#'+(frame+1)+' / '+fmt(trip.data.length)+'   ·   '+fmt(s.n)+(s.span?'–'+fmt(s.n+s.span):'')+' ot/min   ·   '+fmt(s.p,2)+' kPa   ·   '+(Number.isFinite(s.ms)?fmt(s.ms/1000,2)+' s ESP   ·   ':'')+trip.name;
 $('frameInfo').title=$('frameInfo').textContent;
 $('frameInfo').style.overflowWrap='anywhere'
}
function identity(){
 const id=file.id;
 modal('Identifikace a kontrola obrazu','<p>'+esc(file.name)+'</p><p><code>'+id.model+' · '+id.pn+' · SW '+id.sw+'</code></p><p>Velikost 131 072 B. Ověřený rozsah CRC je 0x10000 až 0x125E9. Uložené slovo je na 0x125EA.</p><p>Uloženo <code>'+hex(id.stored,4)+'</code> &nbsp; Výpočet souboru <code>'+hex(id.computed,4)+'</code><br>Aktuální návrh <code>'+hex(crc(file.bytes),4)+'</code></p><p>Rozdíly mimo podporované tabulky a CRC vůči '+esc(refLabels[id.key])+': <b>'+fmt(id.different)+' B</b></p><p>Identifikátory a CRC neurčují kompatibilitu fyzické jednotky. Neúplné čtení může mít platné CRC.</p>')
}
function save(){
 if(busy||file.id.locked)return;
 const b=file.makeCopy(),name=file.id.model+'_'+file.id.sw+'_TEST';
 const action=()=>{
   busy=true;renderStatus();
   send('save',{name,bytes:b64encode(b),history:JSON.stringify(file.history())})
 };
 const changed=catalog.filter(m=>diffCount(file.saved,b,m)>0);
 const extra=changed.some(m=>!m.ok)?' Výběr zahrnuje částečně podloženou mapu.':'';
 choice('Uložit novou kopii BIN?',(file.id.stored!==file.id.computed?'Pozor, vstupní CRC nesouhlasí. Nová kopie ho přepočítá. ':'')+
   file.id.model+' / '+file.id.sw+' · '+file.changed()+' změněných buněk · CRC '+hex(read(b,CRC),4)+'.'+extra+' Vytvoří se BIN a soubor historie. Originál se nepřepíše. Ověření souboru nepotvrzuje bezpečnost pro motor.','Vybrat umístění',action)
}
function sendXdf(){
 if(busy||file.id.locked)return;
 const fn=()=>{const text=xdf(file);busy=true;renderStatus();send('xdf',{name:'Simos2P_'+file.id.model+'_'+file.id.sw,text})};
 choice('Definice pro TunerPro','Export zahrne všech 184 tabulek s pevnými popisky os této verze. Hodnoty Z budou v RAW. Dvanáct částečně podložených map má označení [partial]. XDF neobsahuje BIN ani algoritmus CRC. Po případné úpravě v TunerPro ověř CRC samostatně.','Exportovat XDF',fn)
}
function bind(id,fn){$(id).onclick=e=>guard(()=>fn(e))}
bind('linked',()=>linked?useLocal():managePin());
bind('research',research);bind('proof',mapInfo);
bind('library',library);bind('open',()=>send('open'));bind('close',closeModal);
bind('save',save);bind('xdf',sendXdf);bind('identity',identity);
bind('apply',apply);bind('inc',()=>nudge(1));bind('dec',()=>nudge(-1));bind('revert',restore);
bind('about',howto);bind('info',mapInfo);bind('menu',()=>side('left'));bind('inspector',()=>side('right'));
bind('partial',()=>{filter=filter==='partial'?'all':'partial';$('search').value='';renderList()});
bind('undo',()=>timeStep(false));bind('redo',()=>timeStep(true));bind('history',historyView);
bind('expand',()=>changeView(mode==='3d'?'grid':'3d'));bind('mini',()=>changeView(mode==='3d'?'grid':'3d'));
bind('importTrip',pickTrip);bind('shade',()=>side(null));
for(const a of $$('.closeSide'))a.onclick=()=>side(null);
bind('fav',()=>{if(fav.has(mid))fav.delete(mid);else fav.add(mid);renderList();$('fav').classList.toggle('teal',fav.has(mid));$('fav').querySelector('svg').style.fill=fav.has(mid)?'currentColor':'none'});
$('search').oninput=()=>renderList();
$('search').onkeydown=e=>{if(e.key==='Enter')document.querySelector('.mapLink')?.click()};
$('amount').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();guard(apply)}};
$('method').onchange=()=>{$('amount').value=$('method').value==='set'?value(file.bytes,M(),selected):'';$('amount').focus();$('amount').select()};
$('ref').onchange=e=>{if(e.target.value==='+'){$('ref').value=ref;send('compare')}else{ref=e.target.value;refresh()}};
bind('bars',e=>{const el=e.target.closest('[data-cmp]');if(el){ref=el.dataset.cmp;setList();refresh();changeView('diff')}});
bind('filters',e=>{const b=e.target.closest('button');if(b){filter=b.dataset.filter;renderList()}});
bind('tabs',e=>{const b=e.target.closest('button');if(b)changeView(b.dataset.view)});
bind('catalog',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.map)setMap(b.dataset.map);
 else{const g=cats[+b.dataset.group];if(filter!=='all'||$('search').value){filter='all';$('search').value='';openGroups=new Set([g])}
 else if(openGroups.has(g))openGroups.clear();else openGroups=new Set([g]);renderList();$('catalog').querySelector('[data-group="'+b.dataset.group+'"]')?.scrollIntoView({block:'nearest'})}
});
$('table').onpointerdown=e=>{
 const b=e.target.closest('.cell');if(!b||e.button!==0)return;
 $('stage').focus({preventScroll:true});select(+b.dataset.cell,e.shiftKey);
 if(e.pointerType==='mouse')dragging=true
};
$('table').onpointerover=e=>{const b=e.target.closest('.cell');if(dragging&&e.buttons===1&&b&&+b.dataset.cell!==selected)select(+b.dataset.cell,true)};
window.addEventListener('pointerup',()=>dragging=false);window.addEventListener('blur',()=>dragging=false);
$('table').ondblclick=e=>{const b=e.target.closest('.cell');if(b)revealCell(+b.dataset.cell)};
$('table').oncontextmenu=e=>{e.preventDefault();const b=e.target.closest('.cell');if(!b)return;
 const i=+b.dataset.cell;if(!range().includes(i))select(i);
 modal('Výběr · '+range().length+' buněk','<button class="item" id="copyBlock">Kopírovat hodnoty</button><button class="item" id="pasteBlock">Vložit ze schránky</button><button class="item" id="fromRef">Převzít z '+esc(compName())+'</button><button class="item" id="resetBlock">Vrátit původní hodnoty</button>');
 $('fromRef').disabled=!sameAxes(file.bytes,comp(),M())||file.id.locked||ref==='local';
 $('copyBlock').disabled=!!file.local;
 $('pasteBlock').disabled=$('resetBlock').disabled=file.id.locked;
 for(const [id,fn] of Object.entries({copyBlock:copy,pasteBlock:()=>send('paste'),fromRef:transferReference,resetBlock:restore}))bind(id,()=>{closeModal();fn()})
};
window.addEventListener('keydown',e=>{
 if(!file||$('modal').open||busy)return;
 const k=e.key.toLowerCase(),ctrl=e.ctrlKey||e.metaKey,input=e.target.matches('input,select');
 const fire=fn=>{e.preventDefault();guard(fn)};
 if(k==='escape'){side(null);$('stage').focus();return}
 if(k==='f1')return fire(howto);
 if(ctrl&&k==='s')return fire(save);
 if(ctrl&&k==='o')return fire(()=>send('open'));
 if(input)return;
 if(ctrl){
  if(k==='z')fire(()=>timeStep(e.shiftKey));
  if(k==='y')fire(()=>timeStep(true));if(k==='h')fire(historyView);
  if(k==='c')fire(copy);if(k==='v')fire(()=>send('paste'));
  if(k==='a')fire(()=>{anchor=0;selected=M().len-1;mark()});
  return
 }
 if(k==='/')return fire(()=>{if(innerWidth<=1080)side('left');$('search').focus();$('search').select()});
 if(k==='enter'&&!e.target.closest('button'))return fire(()=>revealCell(selected));
 if(k==='+'||k==='-')return fire(()=>nudge(k==='+'?1:-1));
 if(['1','2','3','4'].includes(k))return fire(()=>changeView(['grid','3d','diff','trip'][Number(k)-1]));
 const d={arrowleft:-1,arrowright:1,arrowup:-M().cols,arrowdown:M().cols}[k];
 if(d)fire(()=>select(selected+d,e.shiftKey,true))
});
new ResizeObserver(()=>requestAnimationFrame(draw)).observe($('stage'));
window.addEventListener('resize',()=>{if(innerWidth>1080)side(null);requestAnimationFrame(draw)});
function receive(m){
 switch(m.op){
 case 'inspectPin':inspectPin(m);break;
 case 'pinned':{
  try{updatePin(privateReference(b64decode(m.bytes),m.name))}
  catch(e){updatePin(null,true);throw e}
  if(testMode)qa('pinned');break
 }
 case 'usePinned':useLocal(m.asMain);break;
 case 'unpinned':updatePin(null);toast('Odkaz byl odpojen. BIN zůstal na disku.');if(testMode)qa('unpinned');break;
 case 'pinUnavailable':updatePin(null,true);if(testMode)qa('missing');break;
 case 'start':
   testMode=m.qa;couldLoad=m.demo;initRefs(m.refs);openFile(refs['7014'],refLabels['7014']);if(testMode)qa();break;
 case 'open':
   openFile(b64decode(m.bytes),m.name,m.history);if(testMode)qa('reloaded');break;
 case 'compare':{
   const b=b64decode(m.bytes),id=classify(b);if(id.locked||id.computed!==id.stored)throw Error('Reference má neznámé změny nebo chybný CRC.');
   other={bytes:b,name:m.name};ref='other';setList();refresh();changeView('diff');break}
 case 'trip':
   trip=tripCsv(m.text,m.name);frame=0;changeView('trip');toast('Načteno '+fmt(trip.data.length)+' vzorků. Vynecháno '+fmt(trip.ignored)+'.');if(testMode)qa('trip');break;
 case 'saved':
   busy=false;file.savedAs(m.name);refresh();toast('Uloženo a znovu ověřeno · '+m.name);if(testMode)qa('saved');break;
 case 'exported':busy=false;renderStatus();toast('Exportováno 184 tabulek · '+m.name);if(testMode)qa('exported');break;
 case 'cancel':busy=false;renderStatus();break;
 case 'error':busy=false;if(file)renderStatus();toast(m.text,true);break;
 case 'paste':paste(m.text);break;
 case 'shot':qa(m.stage);break;
 }
}
function qa(stage='init'){
 const check=(c,t)=>{if(!c)throw Error('QA: '+t)};
 const shot=(stage,w=1440,h=860)=>send('qa',{stage,w,h});
 if(stage==='init'){check(file.id.sw==='7014'&&$('table').querySelectorAll('.cell').length===256,'boot');shot('desktop')}
 if(stage==='desktop'){
  $('partial').click();check($$('.mapLink').length===12,'partial filter');$('partial').click();
  $('search').value='111ba';$('search').dispatchEvent(new Event('input'));
  document.querySelector('[data-map="111BA"]').click();check(M().id==='111BA','search');
  $('search').value='';$('search').dispatchEvent(new Event('input'));
  $('library').click();document.querySelector('[data-lib="7014"]').click();
  setMap('11EAC');select(0);select(17,true);check(range().join(',')==='0,1,16,17','selection');
  $('method').value='add';$('amount').value='2';$('apply').click();check(file.changed()===4,'block');
  $('undo').click();check(!dirty,'block undo');select(221);$('toast').hidden=true;
  document.querySelector('[data-view="3d"]').click();shot('surface',1366,700)
 }
 if(stage==='surface'){changeView('diff');shot('diff',1280,720)}
 if(stage==='diff'){setMap('10C50');changeView('grid');shot('curve',1024,720)}
 if(stage==='curve'){setMap('11EAC');if(couldLoad)send('personal');else qa('trip')}
 if(stage==='trip'){if(couldLoad){check(trip.data.length===4795,'trip data '+trip.data.length);showFrame(330)}$('toast').hidden=true;shot('drive',1366,720)}
 if(stage==='drive'){changeView('grid');shot('mobile',390,796)}
 if(stage==='mobile'){openFile(refs['7016'],'7016');setMap('12498');check(!sameAxes(file.bytes,refs['7014'],M()),'axis');shot('version',1280,760)}
 if(stage==='version'){
   openFile(refs['7014'],'Série 7014');setMap('11EAC');const before=value(file.bytes,M(),selected);
   nudge(1);check(value(file.bytes,M(),selected)===before+1&&dirty,'edit');timeStep(false);check(!dirty,'undo');timeStep(true);check(dirty,'redo');
   timeStep(false);const diff=rawValues(refs.V5,M()).flatMap((v,i)=>v!==value(file.bytes,M(),i)?[[i,v]]:[]);
   check(diff.length===9,'diff');submit(diff,'Test');check(file.makeCopy().every((v,i)=>v===refs.V5[i]),'build V5');
   save();$('confirmAction').click()
 }
 if(stage==='saved'){check(!dirty,'clean');send('qa',{stage:'reload'})}
 if(stage==='reloaded'){check(file.index===1&&!file.journalError,'load log');timeStep(false);check(file.makeCopy().every((v,i)=>v===refs['7014'][i]),'undo after reload');timeStep(true);sendXdf();$('confirmAction').click()}
 if(stage==='exported'){
   $('research').click();check($$('[data-gap]').length===12,'open list');
   check(catalog.every(m=>m.ok!==Object.hasOwn(gaps,m.id)),'all states');
   document.querySelector('[data-gap="10D24"]').click();
   check(mid==='10D24'&&!$('proof').hidden,'map evidence');
   $('proof').click();check($('content').innerText.includes('F690'),'proof');closeModal();
   setMap('111BA');$('research').click();$('toast').hidden=true;shot('gaps',1366,720)
 }
 if(stage==='gaps'){closeModal();send('qa',{stage:'testPin'})}
 if(stage==='pinned'){
   if(!window.pinTested){
    check(linked.name==='reference','local alias');window.pinTested=true;
    send('qa',{stage:'testRestore'});return
   }
   useLocal(false);check(ref==='local','reference');
   let blocked=false;try{transferReference()}catch{blocked=true}check(blocked&&!dirty,'private transfer');
   $('linked').click();check(file.local&&file.id.locked&&$('save').disabled&&$('xdf').disabled&&ref==='7014','read-only');
   check(mode==='diff'&&filter==='diff'&&mid==='11EAC','local comparison');
   shot('privateFixture',1280,720)
 }
 if(stage==='privateFixture')send('qa',{stage:'testMissing'});
 if(stage==='missing'){check(!file.local&&!linked&&linkError,'missing reference');send('unpin')}
 if(stage==='unpinned'){check(!linked&&!linkError,'disconnect');send('qa',{stage:'end',info:'PASS: native, private link, 12 open items, CRC, V5 round-trip, sidecar history, 7016 axes, XDF, frames '+(trip?.data.length||0)})}
}
function reportError(e){
 if(testMode)send('qa',{stage:'fail',info:String(e.stack||e)});else toast(e.message||String(e),true)
}
window.addEventListener('error',e=>reportError(e.error||e.message));
bridge.addEventListener('message',e=>{try{receive(e.data)}catch(err){reportError(err)}});
send('ready');
