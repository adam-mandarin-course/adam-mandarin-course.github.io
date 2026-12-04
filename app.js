(function(){
if(window.__ai||!window.Android||!Android.updInfo)return;window.__ai=1;
function $(i){return document.getElementById(i)}
["inst","off"].forEach(function(i){var e=$(i);if(e)e.style.display="none"});
var K="tp1";function ld(){try{return JSON.parse(localStorage.getItem(K))||{}}catch(e){return{}}}
function cnt(){var l=ld().l||{},d=0;for(var k in l)if(l[k].d)d++;return d}
var info={};try{info=JSON.parse(Android.updInfo())}catch(e){}
var bk=$("bk"),c=document.createElement("div");
c.style.cssText="background:#fffaf0;border-radius:12px;padding:14px;margin:12px 0;border:1px solid #e2c9a0";
c.innerHTML='<b style="color:#5f8a5a">&#10003; Everything is inside this app</b><div id="um" style="color:#8a7658;font-size:14px;margin:6px 0 10px"></div><div style="background:#eadfc6;border-radius:6px;height:12px;overflow:hidden"><div id="ub" style="height:12px;width:0;background:#7fa874"></div></div><button id="ubt" style="margin-top:10px;width:100%;padding:14px;border:0;border-radius:10px;background:#c0623f;color:#fff;font-weight:700;font-size:17px">Update</button>';
if(bk&&bk.parentNode)bk.parentNode.insertBefore(c,bk);else document.body.appendChild(c);
var um=$("um"),ub=$("ub"),bt=$("ubt");
um.textContent="All lessons, videos and quizzes are saved in the app. It works with no internet. Lessons version "+(info.v||"?")+". Tap Update to get new or changed lessons. Only the new parts are downloaded.";
bt.onclick=function(){bt.disabled=true;ub.style.width="0";um.textContent="Checking...";Android.updStart()};
window.__upd=function(m,p,s){um.textContent=m;if(p>=0)ub.style.width=Math.min(100,p)+"%";if(s==0)bt.disabled=true;else{bt.disabled=false;if(s==2){bt.disabled=true;setTimeout(function(){location.reload()},1200)}}};
try{var st=JSON.parse(Android.updState());if(st&&st.s==0){bt.disabled=true;window.__upd(st.m,st.p,0)}}catch(e){}
var x=$("bkx");if(x){var n=x.cloneNode(true);x.parentNode.replaceChild(n,x);var m=$("bkmsg");
n.onclick=function(){var o=ld();o.app="taiyang";o.saved=new Date().toISOString();try{o.bgm=localStorage.getItem("bgm")}catch(e){}var nm="taiyang-progress-"+o.saved.slice(0,10)+".json";Android.saveFile(nm,JSON.stringify(o));m.textContent="Saved "+nm+" in your Downloads folder. "+cnt()+" lesson(s) finished. Send it to yourself on WhatsApp to keep a copy."}}
})();
