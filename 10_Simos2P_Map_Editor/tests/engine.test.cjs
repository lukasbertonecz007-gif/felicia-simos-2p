// Run from the application directory, after build.ps1.
const fs=require('fs'),vm=require('vm'),A=require('node:assert/strict');
const text=p=>fs.readFileSync(p,'utf8');
const sandbox={atob,btoa,CATALOG:JSON.parse(text('build/catalog.json'))};
vm.createContext(sandbox);
vm.runInContext(text('src/engine.js')+'\nObject.assign(this,{catalog,refs,initRefs,ImageFile,xdf,axes,byId,crc,value,sameAxes,tripCsv,footprint,diffCount,classify})',sandbox);
const {catalog,refs,initRefs,ImageFile,xdf,axes,byId,crc,value,sameAxes,tripCsv,footprint,diffCount,classify}=sandbox;
const privateReference=vm.runInContext('privateReference',sandbox);
initRefs(JSON.parse(text('build/refs.json')));
const base=refs['7014'],m=byId['11EAC'];
A.equal(catalog.length,184);
A.equal(catalog.filter(x=>x.ok).length,172);
A.equal(crc(base),0xA3CB);A.equal(crc(refs['7016']),0x6006);A.equal(crc(refs['V3']),0x878B);A.equal(crc(refs['V5']),0xDF05);A.equal(crc(refs['50.TUN']),0xD54B);
A.equal(diffCount(base,refs.V3,m),18);A.equal(diffCount(base,refs.V5,m),9);A.equal(diffCount(base,refs['50.TUN'],m),36);
A.equal(sameAxes(base,refs['7016'],byId['12498']),false);
A.throws(()=>classify(base.slice(1)));A.throws(()=>classify(new Uint8Array(131072)));
const foreign=base.slice();foreign[0x4100]^=1;const ro=new ImageFile(foreign,'ro');A.equal(ro.id.locked,true);
A.throws(()=>ro.makeCopy());A.throws(()=>ro.apply([[1,333]],'invalid',m.id));
const badAxis=base.slice();badAxis[0x1099c]^=1;A.throws(()=>classify(badAxis));
const badCRC=base.slice();badCRC[0x125ea]^=1;
const external=base.slice();external[0x125ef]^=1;
const ext=privateReference(external,'Test');
A.equal(ext.local,true);A.ok(ext.id.locked);
A.throws(()=>privateReference(badCRC,'crc'));
A.throws(()=>privateReference(badAxis,'axis'));
A.throws(()=>privateReference(foreign,'code'));
A.throws(()=>privateReference(base,''));
const pinned=new ImageFile(base,'Pinned',null,true);
A.throws(()=>pinned.apply([[1,444]],'no',m.id));A.throws(()=>pinned.makeCopy());A.throws(()=>xdf(pinned));
A.equal(Object.keys(refs).length,5);
const img=new ImageFile(badCRC,'badcrc');A.notEqual(img.id.computed,img.id.stored);A.ok(img.makeCopy().every((v,k)=>v===base[k]));
const ch=new ImageFile(base,'A');
for(const invalid of [[[0,0],[1,-1]],[[1,1.3]],[[1,65536]],[[3,12],[3,12]],[[256,0]]]){
 A.throws(()=>ch.apply(invalid,'invalid',m.id));A.equal(ch.changed(),0)
}
let count=0;
for(const [id,b] of Object.entries(refs)){
 const I=new ImageFile(b,id);
 A.ok(!I.id.locked);
 const xml=xdf(I);
 fs.writeFileSync('build/QA-'+id+'.xdf',xml,'ascii');
 for(const t of catalog){
  const ax=axes(b,t);
  A.equal(t.len,t.rows*t.cols);A.equal(ax[0].labels.length,t.axes[0][2]);
  const v=value(b,t,t.len-1),index=t.len-1;
  I.apply([[index,v^1]],'test',t.id);A.equal(I.changed(),1);
  const c=I.makeCopy();const fresh=new ImageFile(c,'custom',JSON.stringify(I.history()));
  A.equal(fresh.id.locked,false);A.equal(fresh.id.stored,fresh.id.computed);A.equal(fresh.index,1);
  fresh.undo();A.equal(fresh.changed(),1);A.ok(b.every((x,j)=>fresh.bytes[j]===x||j===0x125ea||j===0x125eb));
  fresh.redo();A.equal(fresh.changed(),0);I.undo();A.ok(!I.changed());count++
 }
}
A.throws(()=>tripCsv('rpm;map_kPa\n-1;90','bad'));
A.throws(()=>tripCsv('zdroj;rpm;map_kPa\nDEMO;2450;90','demo'));
const one=tripCsv('rpm;map_kPa\n4448;92\n','csv');
A.equal(footprint(one,base,m).total,1);
A.equal(footprint(one,base,m).hits[221],1);
A.equal(footprint(one,base,byId['121D8']),null);
const csv='zdroj;skupina;typ;bajty hex\nAUTO;018;F4;87 BE 80 2F\nAUTO;005;F4;87 BE 80 2F';
const ride=tripCsv(csv,'a');A.equal(ride.data.length,1);A.equal(ride.data[0].n,4320);A.equal(ride.data[0].p,95);
A.equal(footprint(ride,base,m).total,4);
console.log('PASS',count,'individual map edits, 5 XDFs, boundary, CRC and trip checks');
