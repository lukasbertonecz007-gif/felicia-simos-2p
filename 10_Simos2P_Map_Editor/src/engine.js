'use strict';
const catalog=CATALOG;
const byId=Object.fromEntries(catalog.map(m=>[m.id,m]));
const refs={}, refLabels={'7014':'Série 7014','7016':'Série 7016','V3':'V3','V5':'V5','50.TUN':'50.TUN'};
const refKeys=Object.keys(refLabels);
const CRC=0x125EA, SIZE=0x20000;
const hex=(n,l=5)=>n.toString(16).toUpperCase().padStart(l,'0');
const fmt=(n,d=0)=>n.toLocaleString('cs-CZ',{maximumFractionDigits:d});
const escapeText=t=>String(t??'').replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&apos;'}[c]));
const flat=s=>String(s).normalize('NFD').replace(/\p{M}/gu,'');
const byteText=(b,a,n)=>String.fromCharCode(...b.subarray(a,a+n));
const read=(b,a,w=2)=>w===1?b[a]:b[a]|b[a+1]<<8;
function write(b,a,w,v){b[a]=v;if(w===2)b[a+1]=v>>8}
const maximum=m=>m.w===1?255:65535;
const addr=(m,i)=>m.addr+m.w*i;
const value=(b,m,i)=>read(b,addr(m,i),m.w);
const b64decode=s=>Uint8Array.from(atob(s),x=>x.charCodeAt(0));
function b64encode(b){
 let text='';for(let i=0;i<b.length;i+=16384)text+=String.fromCharCode(...b.subarray(i,i+16384));return btoa(text)
}
function crc(b){
 let c=read(b,0x10044);
 for(let i=65536;i<CRC;i++){c^=b[i];for(let j=0;j<8;j++)c=c&1?(c>>1)^0xA001:c>>1}
 return c
}
const allowed=new Uint8Array(SIZE);
allowed[CRC]=allowed[CRC+1]=1;
for(const m of catalog){
 m.rows=m.axes.length===1?1:m.axes[0][2];m.cols=m.axes.at(-1)[2];m.len=m.rows*m.cols;
 allowed.fill(1,m.addr,m.addr+m.len*m.w);
}
function initRefs(source){
 for(const k of refKeys){const b=b64decode(source[k]);if(b.length!==SIZE||crc(b)!==read(b,CRC))throw Error('Chyba integrované reference '+k);refs[k]=b}
}
function classify(b){
 if(b.length!==SIZE)throw Error('Neplatná délka. Simos 2P vyžaduje 131 072 B, soubor má '+fmt(b.length)+' B.');
 const model=byteText(b,0x18000,7),sw=byteText(b,0x1007f,4),pn=byteText(b,0x18014,10);
 const key={'5WP4326/7014':'7014','5WP4329/7016':'7016','5WP4352/7014':'50.TUN'}[model+'/'+sw];
 if(!key||pn!=='047906030N')throw Error('Nepodporovaný obraz. Očekávám 047906030N s 4326/7014, 4329/7016 nebo známým rozložením 4352/7014.');
 const ref=refs[key];let different=0;
 for(let a=0;a<SIZE;a++)if(!allowed[a]&&b[a]!==ref[a])different++;
 for(const m of catalog)for(const [id,w,count] of m.axes){
   const start=parseInt(id,16);
   for(let i=0;i<w*(1+count);i++)if(b[start+i]!==ref[start+i])throw Error('Neznámé nebo porušené rozložení osy '+id+'. Soubor nebyl otevřen.');
 }
 return {model,sw,pn,key,stored:read(b,CRC),computed:crc(b),different,locked:different!==0};
}
// A pinned file is a separate, read-only overlay. No new public reference or map layout.
function privateReference(bytes,name){
 const id=classify(bytes);
 if(id.stored!==id.computed)throw Error('Místní reference nemá platné CRC.');
 const b=refs[id.key];
 for(let i=0;i<65536;i++)if(bytes[i]!==b[i])throw Error('Neshoda v programové části. Neúplné čtení nelze připnout.');
 if(typeof name!=='string'||!name.trim()||name.trim().length>32)throw Error('Název musí mít 1 až 32 znaků.');
 return {bytes:bytes.slice(),name:name.trim(),id,local:true}
}
function sameImage(a,b){return a.length===b.length&&a.every((v,i)=>v===b[i])}
function axes(b,m){
 return m.axes.map(([id,w,n,unit,gain,offset])=>{
   const a=parseInt(id,16);
   const raw=Array.from({length:n},(_,i)=>read(b,a+w*(i+1),w));
   return {id,unit,raw,labels:raw.map(v=>Number((v*gain+offset).toFixed(6)))};
 });
}
const sameAxes=(a,b,m)=>m.axes.every(([id,w,n])=>{
 const s=parseInt(id,16);return a.subarray(s,s+w*(1+n)).every((v,i)=>v===b[s+i]);
});
function diffCount(a,b,m){let n=0;for(let i=0;i<m.len;i++)if(value(a,m,i)!==value(b,m,i))n++;return n}
class ImageFile{
 constructor(b,title,journal=null,local=false){
   this.id=classify(b);this.bytes=b.slice();this.name=title;this.source=title;this.base=b.slice();this.saved=b.slice();
   this.local=local;
   if(local){this.id.locked=true;journal=null}
   this.actions=[];this.index=0;this.journalError=false;
   if(journal)try{this.restore(JSON.parse(journal))}catch{this.journalError=true}
 }
 restore(log){
   if(log.format!=='SimosMapHistory/1'||!Array.isArray(log.actions)||log.actions.length>10000||!Number.isInteger(log.startCRC))throw Error();
   const base=this.bytes.slice();
   for(const action of log.actions.slice().reverse()){
     const m=byId[action.map];
     if(!Object.hasOwn(byId,action.map)||!Array.isArray(action.cells)||!action.cells.length||action.cells.length>m.len||typeof action.label!=='string'||typeof action.time!=='string')throw Error();
     for(const [i,old,v] of action.cells){
       if(!Number.isInteger(i)||i<0||i>=m.len||!Number.isInteger(old)||old<0||old>maximum(m)||value(base,m,i)!==v)throw Error();
       write(base,addr(m,i),m.w,old);
     }
   }
   if(crc(base)!==log.startCRC)throw Error();
   this.base=base;this.source=String(log.source);this.actions=log.actions;this.index=log.actions.length;
 }
 apply(changes,label,map){
   if(this.id.locked)throw Error('Neznámé změny mimo tabulky. Povoleno je jen čtení.');
   const m=byId[map],cells=[],seen=new Set();
   if(!m)throw Error('Chybí mapa.');
   for(const [i,v] of changes){
     if(!Number.isInteger(i)||i<0||i>=m.len||seen.has(i))throw Error('Výběr přesahuje mapu.');
     seen.add(i);
     if(!Number.isInteger(v)||v<0||v>maximum(m))throw Error('Hodnota musí být celé číslo v rozsahu 0 až '+maximum(m)+'. Změna se neprovedla.');
     const old=value(this.bytes,m,i);if(old!==v)cells.push([i,old,v]);
   }
   if(!cells.length)return false;
   if(this.index>=10000)throw Error('Limit historie. Ulož kopii a začni novou relaci.');
   this.actions.length=this.index;this.actions.push({map,label,cells,time:new Date().toISOString()});this.redo();return true;
 }
 undo(){if(!this.index||this.id.locked)return;const op=this.actions[--this.index],m=byId[op.map];for(const [i,v] of op.cells)write(this.bytes,addr(m,i),m.w,v);return op}
 redo(){if(this.index===this.actions.length||this.id.locked)return;const op=this.actions[this.index++],m=byId[op.map];for(const [i,,v] of op.cells)write(this.bytes,addr(m,i),m.w,v);return op}
 changed(){return catalog.reduce((n,m)=>n+diffCount(this.bytes,this.saved,m),0)}
 history(){return {format:'SimosMapHistory/1',source:this.source,startCRC:crc(this.base),actions:this.actions.slice(0,this.index)}}
 makeCopy(){
  if(this.id.locked)throw Error('Pouze pro čtení.');
  const b=this.bytes.slice();write(b,CRC,2,crc(b));return b
 }
 savedAs(name){this.name=name;this.bytes=this.makeCopy();this.saved=this.bytes.slice();this.id=classify(this.bytes)}
}
function signed(v){return (v>0?'+':'')+String(v).replace('-', '−')}
function deltaPct(a,b){return b===0?(a===0?'0 %':'—'):(a>b?'+':'')+fmt(100*(a/b-1),2)+' %'}
function xdf(image){
 if(image.id.locked)throw Error('Export je u obrazů pouze pro čtení vypnutý.');
 const ascii=s=>escapeText(flat(s).replaceAll('°','deg').replaceAll('×','x').replaceAll('−','-').replaceAll('Δ','d').replace(/[^\x20-\x7E]/g,' '));
 const groups=[...new Set(catalog.map(m=>m.group))];
 const v=image.id.model+' '+image.id.sw;
 const out=['<XDFFORMAT version="1.50">','<XDFHEADER>','<flags>0x1</flags><fileversion>1.0</fileversion>',
   '<deftitle>Simos 2P '+v+' / 047906030N</deftitle>',
   '<description>184 tabulek. Z hodnoty jsou RAW. Osy pro konkretni verzi. CRC zkontrolujte zvlast v Simos 2P Map Editoru.</description>',
   '<author>Simos 2P Map Editor</author><baseoffset>0</baseoffset>',
   '<DEFAULTS datasizeinbits="8" sigdigits="0" outputtype="1" signed="0" lsbfirst="1" float="0" />',
   '<REGION type="0xFFFFFFFF" startaddress="0x0" size="0x20000" regionflags="0x0" name="EPROM" desc="Simos 2P 128 KiB" />',
   ...groups.map((g,i)=>'<CATEGORY index="0x'+hex(i,1)+'" name="'+ascii(g)+'" />'),'</XDFHEADER>'];
 const math='<MATH equation="X"><VAR id="X" /></MATH>';
 function axis(id,ax){
   out.push('<XDFAXIS id="'+id+'" uniqueid="0x0">','<EMBEDDEDDATA mmedelementsizebits="16" mmedmajorstridebits="-32" mmedminorstridebits="0" />',
    '<units>'+ascii(ax.unit)+'</units><indexcount>'+ax.labels.length+'</indexcount><outputtype>2</outputtype><datatype>0</datatype><unittype>0</unittype>',
    ...ax.labels.map((v,i)=>'<LABEL index="'+i+'" value="'+v+'" />'),math,'</XDFAXIS>');
 }
 for(const [n,m] of catalog.entries()){
   const ax=axes(image.bytes,m);
   out.push('<XDFTABLE uniqueid="0x'+hex(256+n,4)+'" flags="0x30">',
     '<title>'+m.id+' '+ascii(m.title)+(m.ok?'':' [partial]')+'</title>',
     '<description>'+ascii(m.role)+' RAW '+m.w*8+' bit. '+ascii(m.axisInfo)+'</description>',
     '<CATEGORYMEM index="0" category="'+(groups.indexOf(m.group)+1)+'" />');
   axis('x',ax.at(-1));axis('y',ax.length>1?ax[0]:{unit:'',labels:[0]});
   out.push('<XDFAXIS id="z">','<EMBEDDEDDATA mmedtypeflags="0x02" mmedaddress="0x'+m.id+'" mmedelementsizebits="'+m.w*8+'" mmedrowcount="'+m.rows+'" mmedcolcount="'+m.cols+'" mmedmajorstridebits="0" mmedminorstridebits="0" />',
   '<units>raw</units><decimalpl>0</decimalpl><min>0.000000</min><max>'+maximum(m)+'.000000</max><outputtype>1</outputtype>',math,'</XDFAXIS>','</XDFTABLE>');
 }
 return out.concat('</XDFFORMAT>','').join('\r\n')
}
function csvFields(s,sep){
 const cols=[];let cur='',quote=false;
 for(let i=0;i<s.length;i++){
    if(s[i]==='"'){if(quote&&s[i+1]==='"'){i++;cur+='"'}else quote=!quote}
    else if(!quote&&s[i]===sep){cols.push(cur.trim());cur=''}else cur+=s[i]
 }
 cols.push(cur.trim());return cols
}
function tripCsv(text,name){
 const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/).filter(s=>s.trim());
 if(lines.length<2)throw Error('Soubor neobsahuje vzorky.');
 const sep=lines[0].includes(';')?';':lines[0].includes('\t')?'\t':',';
 const h=csvFields(lines[0],sep).map(x=>flat(x.toLowerCase()));
 const col=(...t)=>h.findIndex(z=>t.includes(z));
 const raw=col('bajty hex','data hex','f4 hex','f4'),group=col('skupina'),kind=col('typ','odpoved'),src=col('zdroj'),id=col('relace');
 const rpm=col('ot/min','ot/min min dle e24e','ot/min dolni','ot_min_od','ot_od','rpm_min','rpm','ot_min','rpm_od');
 const p=col('tlak kpa','tlak ecu kpa','map_kpa','map','kpa','map kpa'),tm=col('ms esp','ms_esp','ms_od_prvniho');
 const data=[];let ignored=0,examples=0;const basis=col('podklad','prevod');
 const num=s=>s?.trim()?Number(s.replace(',','.')):NaN;
 for(let i=1;i<lines.length;i++){
   const a=csvFields(lines[i],sep);
   if(src>=0&&a[src]!=='AUTO'){examples++;continue}
   if(basis>=0&&!['ROM','02','E7'].includes(a[basis])){ignored++;continue}
   const g=group<0?18:Number(a[group]);
   if(![3,4,12,15,16,18].includes(g)){ignored++;continue}
   let speed=num(a[rpm]),map=num(a[p]),span=0;
   const val=(a[raw]||'').replace(/\s/g,'');
   if(raw>=0&&/^[\da-f]{8}$/i.test(val)&&(kind<0||a[kind]==='F4')){
      const n=parseInt(val.slice(0,2),16)*32,u=parseInt(val.slice(2,4),16)/2;
      if((!isNaN(speed)&&speed!==n)||(!isNaN(map)&&map!==u)){ignored++;continue}
      speed=n;map=u;span=31;
   }else if(raw>=0&&kind>=0&&a[kind]!=='E7'){ignored++;continue}
   else if(/min|dolni|od$/.test(h[rpm])&&!['ot/min','ot_min'].includes(h[rpm]))span=31;
   if(!Number.isFinite(speed)||!Number.isFinite(map)||speed<600||speed>8160||map<=0||map>127.5){ignored++;continue}
   data.push({n:speed,p:map,span,g,ms:num(a[tm]),session:a[id]||'1'});
   if(data.length>150000)throw Error('Použij kratší záznam do 150 000 platných vzorků.');
 }
 if(!data.length)throw Error(examples?'Ukázková data nejsou měření z auta.':'Nenašel jsem současné otáčky a absolutní MAP. Použij ZIP z FeliciaDiag nebo CSV s rpm a map_kPa.');
 return {data,name,ignored:ignored+examples};
}
// Only direct RPM x MAP axes. These are geometric interpolation supports, not evidence of activation.
const roadIds=new Set('11EAC 111BA 11072 110B2 110FE 112C2 1139A 113C6 117F0 11830 11870 118B0 1191C 11A10'.split(' '));
function support(nodes,v,d){
 if(v<=nodes[0])return [0];
 let i=nodes.length-1;while(i>0&&nodes[i]>v)i--;
 return d||nodes[i]===v||i===nodes.length-1?[i]:[i,i+1]
}
function footprint(trip,b,m){
 if(!trip||!roadIds.has(m.id))return null;
 const [row,col]=axes(b,m);const hits=new Uint32Array(m.len);
 if(row.unit!=='ot/min'||col.unit!=='kPa')return null;
 const at=s=>{
   const n=row.id==='1099A'||row.id==='10AF6'||row.id==='10BA4'||row.id==='10BDA'?s.n:Math.floor(s.n/32)*32;
   const ys=new Set(support(row.labels,n,m.discrete));
   if(s.span&&['1099A','10AF6','10BA4','10BDA'].includes(row.id))for(const i of support(row.labels,n+s.span,m.discrete))ys.add(i);
   const xs=support(col.labels,s.p,m.discrete),idx=[];
   for(const y of ys)for(const x of xs)idx.push(y*m.cols+x);
   return idx
 };
 for(const s of trip.data)for(const i of at(s))hits[i]++;
 return {hits,at,total:hits.filter(Boolean).length,peak:Math.max(...hits)}
}
