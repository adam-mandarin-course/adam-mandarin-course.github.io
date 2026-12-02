function faststart(ab){
 var dv=new DataView(ab),n=ab.byteLength,p=0,atoms=[];
 while(p<n){var s=dv.getUint32(p),t=String.fromCharCode(dv.getUint8(p+4),dv.getUint8(p+5),dv.getUint8(p+6),dv.getUint8(p+7));
  if(s==1)throw new Error("64-bit atom size unsupported");if(s==0)s=n-p;if(s<8)throw new Error("bad atom");atoms.push({t:t,s:s,p:p});p+=s}
 if(p!==n)throw new Error("atom walk mismatch");
 var ft=atoms.filter(function(a){return a.t=="ftyp"})[0],mo=atoms.filter(function(a){return a.t=="moov"})[0],md=atoms.filter(function(a){return a.t=="mdat"})[0];
 if(!ft||!mo||!md)throw new Error("missing atom");
 if(mo.p<md.p)throw new Error("already faststart");
 var moov=ab.slice(mo.p,mo.p+mo.s),mv=new DataView(moov),shift=mo.s,patched=0;
 var cont={moov:1,trak:1,mdia:1,minf:1,stbl:1};
 function walk(a,b){var q=a;while(q<b){var s=mv.getUint32(q),t=String.fromCharCode(mv.getUint8(q+4),mv.getUint8(q+5),mv.getUint8(q+6),mv.getUint8(q+7));
  if(s<8)throw new Error("bad inner atom");
  if(cont[t])walk(q+8,q+s);
  else if(t=="stco"){var c=mv.getUint32(q+12);for(var i=0;i<c;i++){var o=q+16+4*i,v=mv.getUint32(o)+shift;if(v>0xFFFFFFFF)throw new Error("stco overflow");mv.setUint32(o,v);patched++}}
  else if(t=="co64"){var c2=mv.getUint32(q+12);for(var j=0;j<c2;j++){var o2=q+16+8*j;var hi=mv.getUint32(o2),lo=mv.getUint32(o2+4);var tot=hi*4294967296+lo+shift;mv.setUint32(o2,Math.floor(tot/4294967296));mv.setUint32(o2+4,tot%4294967296);patched++}}
  q+=s}}
 walk(8,mo.s);
 var parts=[ab.slice(ft.p,ft.p+ft.s),moov];
 atoms.forEach(function(a){if(a.t!="ftyp"&&a.t!="moov")parts.push(ab.slice(a.p,a.p+a.s))});
 return {parts:parts,patched:patched};
}
if(typeof module!=="undefined")module.exports=faststart;
