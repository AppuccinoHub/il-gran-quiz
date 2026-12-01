/*
  IL GRAN QUIZ LIVE — shared code (connection layer + helpers)
  Original work created by Assunta Scotto, December 1, 2026.
  © 2026 Assunta Scotto. All rights reserved.
  If you are reading this on a site that is not Assunta Scotto's, it was copied without permission.
*/
(function(g){
'use strict';
var IGQ=g.IGQ={author:'Assunta Scotto',created:'December 1, 2026'};
IGQ.VALUES=[100,200,300,400,500];
IGQ.MAXTEAMS=8;
IGQ.TEAMCOLORS=['#e8564f','#3fa7ff','#46d17b','#f6c744','#c58bff','#ff9a3d','#2fd6c9','#ff7ac8'];

var doc=g.document;
IGQ.$=function(s){return doc.querySelector(s);};
IGQ.el=function(t,c,x){var e=doc.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;};
IGQ.show=function(id){var s=doc.querySelectorAll('.screen');for(var i=0;i<s.length;i++)s[i].classList.remove('on');IGQ.$('#'+id).classList.add('on');try{g.scrollTo(0,0);}catch(e){}};
IGQ.lsGet=function(k){try{var v=g.localStorage.getItem(k);return v?JSON.parse(v):null;}catch(e){return null;}};
IGQ.lsSet=function(k,v){try{g.localStorage.setItem(k,JSON.stringify(v));}catch(e){}};
IGQ.shuffle=function(a){a=a.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;};
/* answers: ignore accents, capitals, punctuation, extra spaces */
IGQ.norm=function(x){return String(x).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/[…’'`«»"“”.,!?;:]/g,'').replace(/\s+/g,' ').trim();};
/* team names: plain text only, 20 characters */
IGQ.cleanName=function(x){return String(x==null?'':x).replace(/[<>&"\u0000-\u001f]/g,'').replace(/\s+/g,' ').trim().slice(0,20);};
IGQ.nameKey=function(x){return IGQ.norm(IGQ.cleanName(x));};
IGQ.makeCode=function(){var L='ABCDEFGHJKMNPQRSTUVWXYZ',s='';for(var i=0;i<4;i++)s+=L.charAt(Math.floor(Math.random()*L.length));return s;};
IGQ.cleanCode=function(x){return String(x||'').toUpperCase().replace(/[^A-Z]/g,'').slice(0,4);};

/* dialog (alert/confirm/prompt do not work in every school browser view) */
IGQ.ask=function(msg,onYes,okLabel){
 var d=IGQ.$('#dlg');IGQ.$('#dlgMsg').textContent=msg;IGQ.$('#dlgYes').textContent=okLabel||'OK';d.style.display='flex';
 function close(){d.style.display='none';IGQ.$('#dlgYes').onclick=null;IGQ.$('#dlgNo').onclick=null;}
 IGQ.$('#dlgYes').onclick=function(){close();onYes();};IGQ.$('#dlgNo').onclick=close;IGQ.$('#dlgYes').focus();
};

/* sound (teacher screen only) */
var actx=null;
IGQ.soundOn=true;
IGQ.tone=function(f,d,type,when){
 if(!IGQ.soundOn)return;
 try{actx=actx||new (g.AudioContext||g.webkitAudioContext)();var o=actx.createOscillator(),gn=actx.createGain(),t=actx.currentTime+(when||0);
  o.type=type||'sine';o.frequency.value=f;gn.gain.setValueAtTime(.0001,t);gn.gain.exponentialRampToValueAtTime(.18,t+.02);gn.gain.exponentialRampToValueAtTime(.0001,t+d);
  o.connect(gn);gn.connect(actx.destination);o.start(t);o.stop(t+d+.05);}catch(e){}
};
IGQ.sndOk=function(){IGQ.tone(660,.14,'triangle');IGQ.tone(880,.2,'triangle',.12);IGQ.tone(1175,.3,'triangle',.26);};
IGQ.sndNo=function(){IGQ.tone(220,.25,'sawtooth');IGQ.tone(165,.35,'sawtooth',.2);};
IGQ.sndOpen=function(){IGQ.tone(520,.08,'square');};
IGQ.confetti=function(){
 var cols=['#f6c744','#46d17b','#ff6b6b','#5db7ff','#c58bff','#fff'];
 for(var i=0;i<110;i++){(function(i){setTimeout(function(){var c=IGQ.el('div','confetti');c.style.left=(Math.random()*100)+'vw';c.style.background=cols[i%cols.length];c.style.animationDuration=(2.4+Math.random()*2.6)+'s';c.style.transform='rotate('+(Math.random()*360)+'deg)';doc.body.appendChild(c);setTimeout(function(){c.remove();},5600);},i*22);})(i);}
};

/* ---------- connection layer ----------
   A "transport" has: kind, uid, init(), set(path,val), on(path,cb)->off, onStatus(cb)
   Values at one path: strings / numbers / small objects. Everything is plain JSON.
   Two kinds:
     "firebase" - the real thing, many laptops (needs config.js)
     "demo"     - tabs in ONE browser talk to each other (for trying it out, no setup)
*/
function getp(db,path){var p=path.split('/'),o=db;for(var i=0;i<p.length;i++){if(o==null||typeof o!=='object')return null;o=o[p[i]];}return o===undefined?null:o;}
function setp(db,path,val){var p=path.split('/'),o=db;for(var i=0;i<p.length-1;i++){if(o[p[i]]==null||typeof o[p[i]]!=='object')o[p[i]]={};o=o[p[i]];}
 if(val==null)delete o[p[p.length-1]];else o[p[p.length-1]]=val;}

/* bus: {load():obj, save(obj), post(), onmsg(fn), uid} */
IGQ.makeLocalTransport=function(bus){
 var subs=[],db=bus.load()||{};
 function fire(){subs.slice().forEach(function(s){var v=getp(db,s.path),j=JSON.stringify(v);if(j!==s.last){s.last=j;s.cb(v==null?null:JSON.parse(j));}});}
 bus.onmsg(function(){db=bus.load()||{};fire();});
 return{
  kind:'demo',uid:bus.uid,
  init:function(){return Promise.resolve(bus.uid);},
  set:function(path,val){db=bus.load()||{};setp(db,path,val==null?null:JSON.parse(JSON.stringify(val)));bus.save(db);bus.post();fire();return Promise.resolve();},
  on:function(path,cb){var s={path:path,cb:cb,last:'\u0000'};subs.push(s);g.setTimeout(function(){if(subs.indexOf(s)<0)return;db=bus.load()||{};var v=getp(db,path);s.last=JSON.stringify(v);cb(v==null?null:JSON.parse(s.last));},0);
   return function(){var i=subs.indexOf(s);if(i>=0)subs.splice(i,1);};},
  onStatus:function(cb){cb(true);}
 };
};
IGQ.browserBus=function(){
 var KEY='igq_demo_db',uid=null;
 try{uid=g.sessionStorage.getItem('igq_demo_uid');if(!uid){uid='demo'+Math.random().toString(36).slice(2,10);g.sessionStorage.setItem('igq_demo_uid',uid);}}catch(e){uid='demo'+Math.random().toString(36).slice(2,10);}
 return{uid:uid,
  load:function(){try{return JSON.parse(g.localStorage.getItem(KEY)||'{}');}catch(e){return {};}},
  save:function(o){try{g.localStorage.setItem(KEY,JSON.stringify(o));}catch(e){}},
  post:function(){},
  onmsg:function(fn){g.addEventListener('storage',function(ev){if(ev.key===KEY)fn();});}};
};

var FB_VER='10.12.2';
function loadScript(src){return new Promise(function(res,rej){var s=doc.createElement('script');s.src=src;s.onload=res;s.onerror=function(){rej(new Error('Could not load '+src));};doc.head.appendChild(s);});}
IGQ.makeFirebaseTransport=function(cfg){
 var db=null,uid=null,statusCbs=[],online=false;
 function setOnline(v){online=v;statusCbs.forEach(function(f){f(v);});}
 return{
  kind:'firebase',get uid(){return uid;},
  init:function(){
   var base='https://www.gstatic.com/firebasejs/'+FB_VER+'/';
   return loadScript(base+'firebase-app-compat.js').then(function(){return loadScript(base+'firebase-auth-compat.js');}).then(function(){return loadScript(base+'firebase-database-compat.js');}).then(function(){
    var fb=g.firebase;if(!fb.apps.length)fb.initializeApp(cfg);
    db=fb.database();
    db.ref('.info/connected').on('value',function(s){setOnline(!!s.val());});
    return new Promise(function(res,rej){
     var done=false,to=g.setTimeout(function(){if(!done){done=true;rej(new Error('Sign-in timed out'));}},15000);
     fb.auth().onAuthStateChanged(function(u){if(u&&!done){done=true;g.clearTimeout(to);uid=u.uid;res(uid);}});
     fb.auth().signInAnonymously().catch(function(e){if(!done){done=true;g.clearTimeout(to);rej(e);}});
    });
   });
  },
  set:function(path,val){return db.ref(path).set(val==null?null:val);},
  on:function(path,cb){var r=db.ref(path),h=r.on('value',function(s){cb(s.val());},function(){});return function(){r.off('value',h);};},
  onStatus:function(cb){statusCbs.push(cb);cb(online);}
 };
};
/* pick the transport: real if config.js has a Firebase config, else demo */
IGQ.getTransport=function(forceDemo){
 if(g.IGQ_TEST_BUS)return IGQ.makeLocalTransport(g.IGQ_TEST_BUS);
 var cfg=g.IGQ_FIREBASE_CONFIG;
 if(cfg&&cfg.apiKey&&cfg.databaseURL&&!forceDemo)return IGQ.makeFirebaseTransport(cfg);
 return IGQ.makeLocalTransport(IGQ.browserBus());
};
IGQ.roomPath=function(code,sub){return 'rooms/'+code+(sub?'/'+sub:'');};
})(typeof window!=='undefined'?window:globalThis);
