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
