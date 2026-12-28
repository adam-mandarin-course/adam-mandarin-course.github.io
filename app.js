(function(){
if(window.__ai||!window.Android||!Android.updInfo)return;window.__ai=1;
function $(i){return document.getElementById(i)}
["inst","off"].forEach(function(i){var e=$(i);if(e)e.style.display="none"});
var K="tp1";function ld(){try{return JSON.parse(localStorage.getItem(K))||{}}catch(e){return{}}}
function cnt(){var l=ld().l||{},d=0;for(var k in l)if(l[k].d)d++;return d}
var x=$("bkx");
if(x){
  var n=x.cloneNode(true);x.parentNode.replaceChild(n,x);
  var m=$("bkmsg");
  n.onclick=function(){
    var o=ld();o.app="taiyang";o.saved=new Date().toISOString();
    try{o.bgm=localStorage.getItem("bgm")}catch(e){}
    var nm="taiyang-progress-"+o.saved.slice(0,10)+".json";
    Android.saveFile(nm,JSON.stringify(o));
    if(m)m.textContent="Saved "+nm+" in your Downloads folder. "+cnt()+" lesson(s) finished. Send it to yourself on WhatsApp to keep a copy.";
  };
}
})();

(function(){
 if(!window.Android||!Android.updInfo||!/^\/(?:index\.html)?$/.test(location.pathname)||document.querySelector('a.card[href="lesson60.html"]'))return;
 try{if((JSON.parse(Android.updInfo())||{}).v<234)return;}catch(e){return;}
 var p='/home234.html', target=p+location.hash;
 fetch(p,{cache:'no-store'}).then(function(r){return r.ok?r.text():''}).then(function(h){
  if(h.indexOf('data-course-home="234"')!==-1&&h.indexOf('href="lesson60.html"')!==-1)location.replace(target);
 }).catch(function(){});
})();

/* Media fallback: a lesson must not fail because the phone holds the file under another name.
   Tries the path the page asks for, then the flat name at the site root, then the media site. */
(function(){
 if(window.__medfb)return;window.__medfb=1;
 var MEDIA="https://adam-mandarin-course.github.io/adam-mandarin-media/";
 function base(u){u=(u||"").split("?")[0].split("#")[0];return u.split("/").pop()||""}
 function chainFor(u){
  var b=base(u),out=[];if(u)out.push(u);
  if(b){var flat="/"+b;if(flat!==u)out.push(flat);var abs=MEDIA+b;if(abs!==u)out.push(abs)}
  return out;
 }
 function failBox(el,text){
  var host=el.parentNode;if(!host)return;
  var d=host.querySelector(".mediafail");
  if(!d){d=document.createElement("div");d.className="mediafail";
   d.style.cssText="margin:10px 0;padding:14px 56px 14px 14px;border-radius:14px;background:#fff6e2;color:#4a2f1f;font:15px/1.5 Georgia,serif";
   host.insertBefore(d,el.nextSibling)}
  d.textContent=text;
 }
 function advance(el){
  var st=el.__fb||(el.__fb={i:0,list:chainFor(el.getAttribute("src")||el.currentSrc||""),want:false});
  if(!st.list.length)st.list=chainFor(el.getAttribute("src")||el.currentSrc||"");
  st.i++;
  if(st.i<st.list.length){
   el.setAttribute("src",st.list[st.i]);
   try{el.load()}catch(x){}
   if(st.want){try{var p=el.play();if(p&&p.catch)p.catch(function(){})}catch(x){}}
   return true;
  }
  if(el.tagName==="VIDEO")failBox(el,"This lesson's video is not on the phone yet. Tap Update and it will fetch it.");
  return false;
 }
 function wire(el){
  if(!el||el.__fbw)return el;el.__fbw=1;
  el.addEventListener("error",function(){advance(el)});
  var op=el.play;
  if(op)el.play=function(){
   try{var f=el.__fb||(el.__fb={i:0,list:chainFor(el.getAttribute("src")||el.currentSrc||""),want:false});f.want=true}catch(x){}
   return op.apply(el,arguments);
  };
  return el;
 }
 document.addEventListener("error",function(e){
  var el=e.target;
  if(!el||(el.tagName!=="VIDEO"&&el.tagName!=="AUDIO"))return;
  if(!el.__fbw){wire(el);advance(el)}
 },true);
 var A0=window.Audio;
 if(A0){
  function A1(src){var a=new A0(src);wire(a);return a}
  A1.prototype=A0.prototype;
  window.Audio=A1;
 }
 var op2=HTMLMediaElement.prototype.play;
 HTMLMediaElement.prototype.play=function(){
  wire(this);
  try{var f=this.__fb||(this.__fb={i:0,list:chainFor(this.getAttribute("src")||this.currentSrc||""),want:false});f.want=true}catch(x){}
  return op2.apply(this,arguments);
 };
})();
