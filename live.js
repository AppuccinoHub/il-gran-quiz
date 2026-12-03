/*
  IL GRAN QUIZ LIVE — host-authoritative class play (PeerJS / WebRTC)
  Original work created for Assunta Scotto, December 1, 2026.
  © 2026 Assunta Scotto. All rights reserved.
  Teacher screen is the host. Students join with a short room code.
  Signaling uses the free public PeerJS broker; media/data is peer-to-peer.
  PeerJS already includes a public TURN relay (stun + turn.peerjs.com) so
  many school NATs still work. Some Chromebook networks block WebRTC entirely.
*/
(function(g){
'use strict';
var PREFIX='igq1-';
var LETTERS='ABCDEFGHJKMNPQRSTUVWXYZ';
var MAX_PLAYERS=24;
var PING_MS=4000;

function wanted(){
 try{return /(?:^|[?&])live=1(?:&|$)/.test(g.location.search);}catch(e){return false;}
}
function $(s,r){return (r||document).querySelector(s);}
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]);});}
function normName(x){return String(x||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,'').trim();}
function cleanName(x){return String(x==null?'':x).replace(/[<>&"\u0000-\u001f]/g,'').replace(/\s+/g,' ').trim().slice(0,20);}
function makeCode(){var s='';for(var i=0;i<5;i++)s+=LETTERS.charAt(Math.floor(Math.random()*LETTERS.length));return s;}
function cleanCode(x){return String(x||'').toUpperCase().replace(/[^A-Z]/g,'').slice(0,5);}
function now(){return Date.now();}
function siteRoot(){
 var path=g.location.pathname||'/';
 if(/\/play\/?$/i.test(path)) path=path.replace(/\/play\/?$/,'/');
 else path=path.replace(/\/[^/]+\.html$/,'/');
 if(path.slice(-1)!=='/') path+='/';
 return g.location.origin+path;
}
function playUrl(code){
 var u=siteRoot()+'play/';
 if(code) u+='?c='+encodeURIComponent(String(code).toUpperCase());
 return u;
}
function displayPlayUrl(){
 return playUrl().replace(/^https?:\/\//,'').replace(/\/$/,'');
}
function displayPlayUrlSoft(){
 return displayPlayUrl().replace(/-/g,'\u2011').replace(/\//g,'/\u200b');
}
function joinUrl(code){
 /* QR and deep links use the short student page; join.html?c= still works. */
 try{return playUrl(code);}catch(e){return 'play/?c='+encodeURIComponent(code||'');}
}


/* ntfy.sh public relay (HTTPS/WSS on port 443, no signup).
   Used when WebRTC is blocked (common on school Chromebooks) and as a
   parallel path so a room still works if PeerJS data channels fail. */
var NTFY='https://ntfy.sh/';
var NTFY_WS='wss://ntfy.sh/';
function ntfyTopics(code){
 var c=String(code||'').toLowerCase();
 return {down:'igq1d'+c, up:'igq1u'+c};
}
function ntfyPub(topic,obj){
 var body=JSON.stringify(obj);
 if(body.length>3900){try{console.warn('IGQ live message large',body.length);}catch(e){}}
 return fetch(NTFY+topic,{method:'POST',body:body,headers:{'Content-Type':'text/plain'}}).catch(function(){});
}
function ntfySub(topic,onMsg){
 var ws=null,stopped=false,retries=0;
 function connect(){
  if(stopped)return;
  try{ws=new WebSocket(NTFY_WS+topic+'/ws');}catch(e){g.setTimeout(connect,1500);return;}
  ws.onmessage=function(ev){
   try{
    var d=JSON.parse(ev.data);
    if(d.event==='message'&&d.message)onMsg(JSON.parse(d.message));
   }catch(e){}
  };
  ws.onclose=function(){if(!stopped){retries++;g.setTimeout(connect,Math.min(8000,500*retries));}};
  ws.onerror=function(){};
 }
 connect();
 return {close:function(){stopped=true;try{ws&&ws.close();}catch(e){}}, raw:function(){return ws;}};
}

var api=null; /* hooks from teacher.html */
var host={
  peer:null, code:'', ready:false, status:'off',
  players:[], /* {id, name, team, conn, connected, token} */
  blocked:{}, /* nameKey -> true */
  buzzOpen:false, buzzLocked:false,
  order:[], /* {id,name,team,t} first buzz per player */
  tried:{}, /* team index tried this clue */
  seq:0,
  ntfy:null, ntfyOk:false, pushTimer:null
};

function state(){return api&&api.getState?api.getState():null;}
function cur(){return api&&api.getCur?api.getCur():null;}
function colors(){return (api&&api.colors)||['#e8564f','#3fa7ff','#46d17b','#f6c744','#c58bff','#ff9a3d'];}
function values(){return (api&&api.values)||[100,200,300,400,500];}

function snapshot(){
 var st=state(), c=cur(), f=api&&api.getFin?api.getFin():null, b=null, clue=null, view='lobby';
 try{b=st&&api.getBoard?api.getBoard():null;}catch(e){}
 if(st&&st.mode==='class'){
  if(document.getElementById('winscr')&&document.getElementById('winscr').classList.contains('on')) view='winner';
  else if(document.getElementById('finalscr')&&document.getElementById('finalscr').classList.contains('on')){
   view=(f&&f.stage===2)?'final-clue':(f&&f.stage>=1)?'final-wager':'final-intro';
  }else if(document.getElementById('clue')&&document.getElementById('clue').classList.contains('on')) view='clue';
  else if(document.getElementById('boardscr')&&document.getElementById('boardscr').classList.contains('on')) view='board';
 }
 if(c&&view==='clue'){
  var worth=(api.getPts?api.getPts():values()[c.r]);
  var stt=st||state();
  clue={
   cat:b?b.cats[c.c].name:'',
   value:values()[c.r],
   worth:worth,
   text:c.cl.q,
   hint:'',
   bank:c.bankOn?(c.bankOrder&&c.bankOrder.length?c.bankOrder:[c.cl.a].concat(c.cl.w||[])):null,
   hintOn:false,
   bankOn:!!c.bankOn,
   hintPct:(stt&&(stt.hintPct!=null||stt.bankPct!=null))?+(stt.hintPct!=null?stt.hintPct:stt.bankPct):0.15,
   bankPct:(stt&&(stt.hintPct!=null||stt.bankPct!=null))?+(stt.hintPct!=null?stt.hintPct:stt.bankPct):0.15,
   resolved:!!c.resolved,
   stealing:!!c.stealing,
   who:answeringLabel(),
   srcLevel:c.cl.srcLevel||c.cl.lv||null,
   draft:!!c.cl.draft
  };
 }
 var final=null;
 if(st&&(view==='final-intro'||view==='final-wager'||view==='final-clue'||view==='winner')){
  var bf=(b&&b.final&&b.final.q&&b.final.a)?b.final:(api&&api.getBoardFinal?api.getBoardFinal():null);
  final={cat:bf&&bf.cat, clue:(view==='final-clue'||view==='winner')?(bf&&bf.q):null, revealed:!!(f&&f.stage===2&&document.getElementById('fAns')&&!document.getElementById('fAns').classList.contains('hid'))};
 }
 return{
  type:'state', seq:++host.seq, code:host.code,
  view:view,
  teams:(st?st.teams:readSetupTeams()).map(function(t,i){return{name:t.name,score:t.score||0,color:colors()[i%6]};}),
  players:host.players.filter(function(p){return !p.kicked;}).map(function(p){return{id:p.id,name:p.name,team:p.team,connected:!!p.connected};}),
  clue:clue,
  buzz:{open:host.buzzOpen, locked:host.buzzLocked, order:host.order.slice(), waiting:waitingForBuzz(), answering:currentBuzzer(), tried:Object.keys(host.tried).map(function(k){return +k;})},
  final:final,
  status:host.status,
  course:st&&st.course||null,
  courseLabel:(st&&st.course&&window.IGQLevels)?IGQLevels.label(st.course):null
 };
}

function readSetupTeams(){
 var box=document.getElementById('teamsIn');if(!box)return [{name:'Team 1',score:0},{name:'Team 2',score:0}];
 return [].map.call(box.querySelectorAll('input'),function(inp,i){return{name:inp.value.trim()||('Team '+(i+1)),score:0};});
}

function send(conn,msg){try{if(conn&&conn.open)conn.send(msg);}catch(e){}}
function relayOut(msg){
 if(host.code)ntfyPub(ntfyTopics(host.code).down,msg);
}
function broadcast(msg){
 msg=msg||snapshot();
 host.players.forEach(function(p){if(p.connected&&p.conn)send(p.conn,msg);});
 relayOut(msg);
}
function push(){
 if(!host.ready)return;
 if(host.pushTimer)return;
 host.pushTimer=g.setTimeout(function(){host.pushTimer=null;broadcast(snapshot());paintHost();},80);
}

function answeringTeam(){
 if(!host.order.length)return null;
 var c=cur();
 if(c&&c.stealing&&c.stealIdx!=null)return c.stealIdx;
 return host.order[0].team;
}
function answeringLabel(){
 var c=cur();
 if(c&&c.resolved)return 'Answered';
 var st=state();var ti=answeringTeam();
 if(ti==null||!st)return host.buzzOpen?'Buzzing is open':'Waiting for a question';
 var p=host.order.filter(function(o){return o.team===ti;})[0];
 var tn=st.teams[ti]?st.teams[ti].name:'Team';
 return tn+' is answering'+(p&&p.name?(' · '+p.name):'');
}
function remainingTeams(){
 var st=state();if(!st)return [];
 var seen={},q=[];
 host.order.forEach(function(o){
  if(host.tried[o.team]||seen[o.team])return;
  if(o.team===answeringTeam())return;
  seen[o.team]=1;q.push(o.team);
 });
 return q;
}
function untriedTeams(){
 var st=state();if(!st)return [];
 var q=[];
 for(var i=0;i<st.teams.length;i++) if(!host.tried[i]) q.push(i);
 return q;
}
function anyoneLeft(){return untriedTeams().length>0;}

function findPlayer(name,allowDisconnected){
 var k=normName(name);
 for(var i=0;i<host.players.length;i++){
  var p=host.players[i];
  if(p.kicked)continue;
  if(normName(p.name)===k&&(allowDisconnected||p.connected||!p.connected))return p;
 }
 return null;
}

function onJoin(conn,msg){
 var name=cleanName(msg.name);
 if(!name||name.length<2){send(conn,{type:'join-err',message:'Please type a nickname (at least 2 letters).'});return;}
 if(host.blocked[normName(name)]){send(conn,{type:'join-err',message:'That nickname was removed from the room. Pick another, or ask the teacher.'});return;}
 var st=state();
 var teams=st?st.teams:readSetupTeams();
 var team=+msg.team;
 if(!(team>=0&&team<teams.length)){send(conn,{type:'join-err',message:'Pick a team.'});return;}
 var existing=null;
 host.players.forEach(function(p){
  if(!p.kicked&&normName(p.name)===normName(name))existing=p;
 });
 if(existing){
  if(existing.connected&&existing.conn&&existing.conn!==conn){
   try{existing.conn.close();}catch(e){}
  }
  existing.conn=conn;existing.connected=true;existing.team=team;existing.id=conn.peer;
  send(conn,{type:'join-ok',playerId:existing.id,name:existing.name,team:existing.team,rejoined:true});
  push();return;
 }
 var live=host.players.filter(function(p){return !p.kicked;}).length;
 if(live>=MAX_PLAYERS){send(conn,{type:'join-err',message:'This room is full ('+MAX_PLAYERS+' players).'});return;}
 var p={id:conn.peer,name:name,team:team,conn:conn,connected:true,kicked:false};
 host.players.push(p);
 send(conn,{type:'join-ok',playerId:p.id,name:p.name,team:p.team,rejoined:false});
 push();
}

function onBuzz(conn,msg){
 if(!host.buzzOpen)return;
 var p=null;
 host.players.forEach(function(x){if(x.conn===conn||x.id===conn.peer)p=x;});
 if(!p||!p.connected||p.kicked)return;
 if(host.tried[p.team])return;
 var already=host.order.some(function(o){return o.id===p.id||o.team===p.team;});
 if(already)return; /* one buzz per team */
 host.order.push({id:p.id,name:p.name,team:p.team,t:now()});
 if(host.order.length===1){
  host.buzzLocked=true; /* first buzzer is locked in; others may still join the order */
 }
 send(conn,{type:'buzz-ack',rank:host.order.length});
 push();
 updateClueWho();
}

function updateClueWho(){
 paintBuzzStage();
}

function onHelp(conn,msg){
 var p=null;
 host.players.forEach(function(x){if(x.conn===conn||(conn&&x.id===conn.peer)||(msg&&msg.from&&x.id===msg.from)||(msg&&msg.name&&normName(x.name)===normName(msg.name)))p=x;});
 if(!p||p.kicked)return;
 var c=cur();
 if(!c||c.resolved)return;
 var kind='bank';
 if(api&&api.requestHelp) api.requestHelp(kind);
 else push();
}
function handleMsg(conn,msg){
 if(!msg||typeof msg!=='object')return;
 if(msg.type==='join')onJoin(conn,msg);
 else if(msg.type==='buzz')onBuzz(conn,msg);
 else if(msg.type==='wager')onWager(conn,msg);
 else if(msg.type==='set-team')onSetTeam(conn,msg);
 else if(msg.type==='final-answer')onFinalAns(conn,msg);
 else if(msg.type==='help')onHelp(conn,msg);
 else if(msg.type==='ping')send(conn,{type:'pong'});
}


function onSetTeam(conn,msg){
 var p=host.players.filter(function(x){return x.conn===conn||x.id===conn.peer;})[0];
 if(!p||p.kicked)return;
 var st=state();
 var teams=st?st.teams:readSetupTeams();
 var team=+msg.team;
 if(!(team>=0&&team<teams.length))return;
 p.team=team;
 send(conn,{type:'join-ok',playerId:p.id,name:p.name,team:p.team,rejoined:true});
 push();
}

function onWager(conn,msg){
 var p=host.players.filter(function(x){return x.conn===conn||x.id===conn.peer;})[0];
 if(!p)return;
 p.wager=Math.max(0,parseInt(msg.amount,10)||0);
 var inp=document.querySelector('[data-live-wager="'+p.team+'"]')||document.querySelector('#wagers input[data-team="'+p.team+'"]');
 /* fill teacher wager box if present */
 var box=document.getElementById('wagers');
 if(box){
  var inputs=box.querySelectorAll('input[type=number], input:not([type])');
  if(inputs[p.team]){
   var st=state();var max=st?Math.max(0,st.teams[p.team].score):0;
   var v=Math.min(max,Math.max(0,p.wager));
   inputs[p.team].value=v;
  }
 }
 push();
}
function onFinalAns(conn,msg){
 var p=host.players.filter(function(x){return x.conn===conn||x.id===conn.peer;})[0];
 if(!p)return;
 p.finalAnswer=String(msg.text||'').trim().slice(0,80);
 paintHost();
 var awards=document.getElementById('fAwards');
 if(awards){
  var notes=awards.querySelectorAll('.live-ans');
  /* decorate later via paintFinalAnswers */
  paintFinalAnswers();
 }
}

function paintFinalAnswers(){
 var awards=document.getElementById('fAwards');if(!awards)return;
 var cards=awards.querySelectorAll('.aw');
 cards.forEach(function(card,i){
  var old=card.querySelector('.live-ans');if(old)old.remove();
  var bits=host.players.filter(function(p){return p.team===i&&p.finalAnswer;}).map(function(p){return p.name+': “'+p.finalAnswer+'”';});
  if(bits.length){
   var d=el('div','live-ans res');d.textContent=bits.join(' · ');
   card.appendChild(d);
  }
 });
}

function kick(nameOrId){
 var p=null;
 host.players.forEach(function(x){if(x.id===nameOrId||normName(x.name)===normName(nameOrId))p=x;});
 if(!p)return;
 p.kicked=true;p.connected=false;
 host.blocked[normName(p.name)]=true;
 send(p.conn,{type:'kicked'});
 try{if(p.conn)p.conn.close();}catch(e){}
 push();
}
function unkick(name){
 delete host.blocked[normName(name)];
 host.players.forEach(function(p){if(normName(p.name)===normName(name))p.kicked=false;});
 push();
}

function openBuzzers(reset){
 if(reset){host.order=[];host.tried={};}
 host.buzzOpen=true;host.buzzLocked=false;push();updateClueWho();
}
function lockBuzzers(){host.buzzOpen=false;host.buzzLocked=true;push();updateClueWho();}
function markTried(ti){if(ti!=null)host.tried[ti]=true;}
function reopenExceptTried(){
 host.buzzOpen=true;host.buzzLocked=false;
 /* drop order entries for tried teams so a new first buzz can lock */
 host.order=host.order.filter(function(o){return !host.tried[o.team];});
 push();updateClueWho();
}

function bindConn(conn){
 conn.on('data',function(msg){handleMsg(conn,msg);});
 conn.on('close',function(){
  host.players.forEach(function(p){if(p.conn===conn)p.connected=false;});
  push();
 });
 conn.on('error',function(){
  host.players.forEach(function(p){if(p.conn===conn)p.connected=false;});
  push();
 });
}

function startPeer(code){
 return new Promise(function(res,rej){
  if(typeof g.Peer!=='function'){rej(new Error('PeerJS did not load. Check the school network.'));return;}
  var id=PREFIX+code.toLowerCase();
  /* Do not pass config.iceServers — PeerJS default already has Google STUN
     plus the public PeerJS TURN relays (eu-0 / us-0.turn.peerjs.com). */
  var peer=new g.Peer(id,{secure:true,debug:0});
  var done=false;
  var to=g.setTimeout(function(){if(!done){done=true;try{peer.destroy();}catch(e){}rej(new Error('Could not reach the matchmaking server.'));}},12000);
  peer.on('open',function(){
   if(done)return;done=true;g.clearTimeout(to);
   host.peer=peer;host.code=code;host.ready=true;host.status='ready';
   res(code);
  });
  peer.on('connection',function(conn){
   conn.on('open',function(){bindConn(conn);});
   bindConn(conn);
  });
  peer.on('error',function(err){
   var t=err&&err.type;
   if(t==='unavailable-id'){
    if(!done){done=true;g.clearTimeout(to);try{peer.destroy();}catch(e){}rej({codeTaken:true});}
    return;
   }
   if(t==='network'||t==='socket-error'||t==='server-error'||t==='socket-closed'){
    host.status='error';
    paintHost();
   }
   if(!done&&t!=='peer-unavailable'){
    /* keep going if already open */
   }
  });
  peer.on('disconnected',function(){
   host.status='reconnecting';
   paintHost();
   try{peer.reconnect();}catch(e){}
  });
 });
}

function beginHost(){
 host.status='starting';
 paintHost();
 var tries=0;
 function attempt(){
  var code=makeCode();
  return startPeer(code).catch(function(err){
   tries++;
   if(err&&err.codeTaken&&tries<8)return attempt();
   throw err;
  });
 }
 return attempt().then(function(code){
  startNtfyHost(code);
  paintHost();
  return code;
 }).catch(function(err){
  /* PeerJS signaling failed — still open a relay-only room so students can join. */
  if(!host.code)host.code=makeCode();
  startNtfyHost(host.code);
  if(host.ntfyOk||true){
   host.ready=true;host.status='ready';
   paintHost();return host.code;
  }
  host.status='error';
  host.error=(err&&err.message)||'Could not start the room.';
  paintHost();
 });
}

function ntfyConn(playerId){
 return {
  peer:playerId, open:true, _relay:true,
  send:function(msg){var m=Object.assign({},msg,{to:playerId});relayOut(m);},
  close:function(){}
 };
}
function startNtfyHost(code){
 if(host.ntfy)try{host.ntfy.close();}catch(e){}
 var tops=ntfyTopics(code);
 host.ntfy=ntfySub(tops.up,function(msg){
  if(!msg||typeof msg!=='object')return;
  var id=msg.from||msg.playerId;
  if(!id)return;
  var p=host.players.filter(function(x){return x.id===id&&!x.kicked;})[0];
  var conn=(p&&p.conn)||ntfyConn(id);
  handleMsg(conn,msg);
 });
 host.ntfyOk=true;
}

function qrFill(node,url,size){
 if(!node)return;
 node.innerHTML='';
 if(typeof g.QRCode!=='function'){
  node.textContent=url;return;
 }
 try{
  new g.QRCode(node,{text:url,width:size||160,height:size||160,colorDark:'#050e30',colorLight:'#ffffff',correctLevel:g.QRCode.CorrectLevel.M});
 }catch(e){node.textContent=url;}
}

function teamNameOf(i){
 var st=state();
 if(st&&st.teams[i]&&st.teams[i].name)return st.teams[i].name;
 return 'Team '+(i+1);
}
function currentBuzzer(){
 var c=cur();
 var ti=answeringTeam();
 if(ti==null)return null;
 var p=host.order.filter(function(o){return o.team===ti && !host.tried[o.team];})[0];
 return {team:ti, name:p?p.name:'', teamName:teamNameOf(ti), stealing:!!(c&&c.stealing)};
}
function waitingForBuzz(){
 var c=cur();
 if(!c||c.resolved)return false;
 return host.buzzOpen && answeringTeam()==null;
}
function paintBuzzStage(){
 if(!wanted())return;
 var clueOn=document.getElementById('clue')&&document.getElementById('clue').classList.contains('on');
 var stage=document.getElementById('buzzStage');
 var who=document.getElementById('clueWho');
 var judge=document.getElementById('judge');
 var ok=document.getElementById('okBtn');
 var no=document.getElementById('noBtn');
 var c=cur();
 if(!clueOn||!c){
  if(stage)stage.style.display='none';
  return;
 }
 if(stage)stage.style.display='block';
 var kicker=stage?stage.querySelector('.buzz-stage-kicker'):null;
 var teamEl=stage?stage.querySelector('.buzz-stage-team'):null;
 var subEl=stage?stage.querySelector('.buzz-stage-sub'):null;
 var orderEl=stage?stage.querySelector('.buzz-stage-order'):null;
 var bz=currentBuzzer();
 var resolved=!!c.resolved;
 var open=waitingForBuzz();
 var cls='buzz-stage';
 var whoText='';
 if(resolved){
  cls+=' done';
  if(kicker)kicker.textContent='Answered';
  if(teamEl)teamEl.textContent='';
  if(subEl)subEl.textContent='';
  whoText=answeringLabel();
 }else if(open){
  cls+=' open';
  if(kicker)kicker.textContent='Buzzing is open!';
  if(teamEl)teamEl.textContent='BUZZ';
  if(subEl)subEl.textContent='Students press BUZZ on their screens.';
  whoText='Buzzing is open';
 }else if(bz){
  cls+=' answering';
  if(kicker)kicker.textContent=bz.stealing?'They can steal':'First to buzz';
  if(teamEl)teamEl.textContent=bz.teamName;
  if(subEl)subEl.textContent=(bz.name?bz.name+' ':'')+'is answering';
  whoText=bz.teamName+' is answering';
 }else{
  cls+=' wait';
  if(kicker)kicker.textContent='';
  if(teamEl)teamEl.textContent='';
  if(subEl)subEl.textContent='';
  whoText='Waiting';
 }
 if(stage)stage.className=cls;
 if(who)who.textContent=whoText;
 if(orderEl){
  var rows=[];
  var seen={};
  host.order.forEach(function(o){
   if(seen[o.team]||host.tried[o.team])return;
   seen[o.team]=1;
   var now=(bz&&o.team===bz.team);
   rows.push('<span class="'+(now?'now':'')+'">'+(now?'Now: ':'Next: ')+esc(teamNameOf(o.team))+'</span>');
  });
  orderEl.innerHTML=rows.join(' ');
  orderEl.style.display=rows.length>1?'flex':'none';
 }
 if(judge){
  var show=!!bz && !resolved;
  judge.style.display=show?'flex':'none';
  judge.classList.toggle('live-judge', true);
 }
 var nobody=document.getElementById('nobodyBtn');
 if(nobody){nobody.style.display=(open && !resolved)?'inline-flex':'none';}
 var done=document.getElementById('doneClue');
 if(done && resolved){done.style.display='inline-flex';done.classList.add('big','back-board');}
 if(ok&&!resolved){
  var extra='';
  try{if(api&&api.pointsLabel){var n=api.pointsLabel();if(n)extra='  +'+n;}}catch(e){}
  ok.textContent='Correct'+extra;
 }
 if(no) no.textContent='Wrong';
}

function paintHost(){
 if(!wanted())return;
 var code=host.code||'—————';
 var url=host.code?joinUrl(host.code):'';
 var n=host.players.filter(function(p){return p.connected&&!p.kicked;}).length;
 var status=host.status==='ready'?'Live · '+(n?n+' joined':'waiting for students')
  :host.status==='starting'?'Starting the room…'
  :host.status==='reconnecting'?'Reconnecting…'
  :host.status==='error'?(host.error||'Could not start the room. You can still play without student devices.')
  :'';

 ['liveCode','liveCodeBoard'].forEach(function(id){var n=document.getElementById(id);if(n)n.textContent=code;});
 ['liveStatus','liveStatusBoard'].forEach(function(id){var n=document.getElementById(id);if(n)n.textContent=status;});
 var shown=displayPlayUrlSoft();
 var lu=document.getElementById('liveJoinUrl');if(lu)lu.textContent=shown;
 var bu=document.getElementById('livePlayUrlBoard');if(bu)bu.textContent=shown;
 var qr1=document.getElementById('liveQR');if(qr1&&host.code&&qr1.getAttribute('data-code')!==host.code){qr1.setAttribute('data-code',host.code);qrFill(qr1,url,220);}
 var qr2=document.getElementById('liveQRBoard');if(qr2&&host.code&&qr2.getAttribute('data-code')!==host.code){qr2.setAttribute('data-code',host.code);qrFill(qr2,url,96);}

 var dock=document.getElementById('buzzDock');
 if(dock){
  var rows=host.order.map(function(o,i){
   var st=state();var tn=st&&st.teams[o.team]?st.teams[o.team].name:('Team '+(o.team+1));
   var curA=answeringTeam()===o.team&&i===0|| (cur()&&cur().stealing&&cur().stealIdx===o.team);
   return '<li class="'+(curA?'now':'')+'"><b>'+(i+1)+'.</b> '+esc(o.name)+' <span>· '+esc(tn)+'</span></li>';
  }).join('');
  var list=dock.querySelector('.buzz-list');
  if(list)list.innerHTML=rows||'<li class="empty">No buzzes yet</li>';
  var lab=dock.querySelector('.buzz-state');
  if(lab)lab.textContent=waitingForBuzz()?'Buzzing is open':(currentBuzzer()?(currentBuzzer().teamName+' is answering'):(host.buzzOpen?'Buzzing is open':'Waiting for a question'));
  paintBuzzStage();
 }
 paintFinalAnswers();
}

function decorateTeam(card,i){
 var names=host.players.filter(function(p){return p.team===i&&!p.kicked;});
 var row=el('div','live-members');
 if(!names.length){row.appendChild(el('span','ghost','no one joined yet'));}
 else names.forEach(function(p){
  var chip=el('span','live-chip'+(p.connected?'':' off'),p.name);
  var x=el('button','kick','×');x.type='button';x.title='Remove '+p.name;x.setAttribute('aria-label','Remove '+p.name);
  x.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();kick(p.id);});
  chip.appendChild(x);row.appendChild(chip);
 });
 card.appendChild(row);
}

function injectChrome(){
 if(document.getElementById('liveSetupBox'))return;
 var setup=document.getElementById('setup');
 var card=setup&&setup.querySelector('.card');
 if(setup&&card){
  var box=el('div');box.id='liveSetupBox';box.className='live-box';
  box.innerHTML='<div id="liveQR" class="live-qr" aria-label="QR code for students"></div>'+
   '<div class="live-main">'+
   '<div class="live-kicker">Go to this page on your Chromebook</div>'+
   '<div class="live-url" id="liveJoinUrl"></div>'+
   '<div class="live-kicker live-kicker-code">Then type this code</div>'+
   '<div class="live-code" id="liveCode">—————</div>'+
   '<div class="live-status" id="liveStatus">Starting the room…</div>'+
   '<p class="live-help">Scan the QR code, or type the page and the 5-letter code. Nickname + team, then buzz. This board stays on your screen.</p>'+
   '<div class="live-acts" style="margin-top:10px"><button type="button" class="btn" id="musicBtnLive">Play Jeopardy music</button></div>'+
   '</div>';
  setup.insertBefore(box,card);
  var sub=document.querySelector('#setup .sub');
  if(sub)sub.textContent='Live class play · students join on their devices and buzz in';
  var h=document.querySelector('#setup h1 small');
  if(h)h.textContent='LIVE CLASS';
 }
 var board=document.getElementById('boardscr');
 if(board){
  var bar=el('div');bar.id='liveBar';bar.className='live-bar';
  bar.innerHTML='<div class="lb-qr" id="liveQRBoard"></div>'+
   '<div class="lb-main">'+
   '<div class="lb-go">Go to: <span id="livePlayUrlBoard"></span></div>'+
   '<div class="lb-row"><span class="lb-kicker">Code</span> <span class="lb-code" id="liveCodeBoard">—————</span></div>'+
   '<div class="lb-status" id="liveStatusBoard"></div></div>'+
   '<div class="lb-acts"><button type="button" class="btn small ghost" id="musicBtnBar">Play Jeopardy music</button><button type="button" class="btn small ghost" id="livePlayersBtn">Players</button></div>';
  var top=board.querySelector('.top');
  if(top)board.insertBefore(bar,top.nextSibling);else board.insertBefore(bar,board.firstChild);
 }
 var clue=document.getElementById('clue');
 if(clue){
  var dock=el('div');dock.id='buzzDock';dock.className='buzz-dock';
  dock.innerHTML='<div class="buzz-head"><span class="buzz-state">Waiting for a question</span></div><ol class="buzz-list"></ol>';
  var foot=clue.querySelector('.cfoot');
  if(foot&&foot.parentNode)foot.parentNode.insertBefore(dock,foot);else clue.appendChild(dock);
  if(!document.getElementById('buzzStage')){
   var stage=el('div');stage.id='buzzStage';stage.className='buzz-stage';stage.style.display='none';
   stage.innerHTML='<div class="buzz-stage-kicker"></div><div class="buzz-stage-team"></div><div class="buzz-stage-sub"></div><div class="buzz-stage-order"></div>';
   var head=clue.querySelector('.chead');
   var parent=head&&head.parentNode?head.parentNode:clue;
   if(head&&head.nextSibling)parent.insertBefore(stage,head.nextSibling);
   else if(head)parent.appendChild(stage);
   else parent.insertBefore(stage,parent.firstChild);
  }
 }
 var dlg=document.getElementById('livePlayersDlg');
 if(!dlg){
  dlg=el('div');dlg.id='livePlayersDlg';
  dlg.innerHTML='<div class="card live-pdlg"><h2>Players in the room</h2><div id="livePlayerList"></div><div class="cfoot"><button type="button" class="btn" id="livePlayersClose">Close</button></div></div>';
  document.body.appendChild(dlg);
 }
 document.addEventListener('click',function(e){
  var t=e.target;
  if(!t)return;
  if(t.id==='livePlayersBtn'){paintPlayerList();document.getElementById('livePlayersDlg').classList.add('on');}
  else if(t.id==='livePlayersClose'||t.id==='livePlayersDlg'){
   if(t.id==='livePlayersDlg'&&e.target!==t)return;
   if(t.id==='livePlayersClose'||t.id==='livePlayersDlg')document.getElementById('livePlayersDlg').classList.remove('on');
  }
  else if(t.id==='musicBtnLive'||t.id==='musicBtnBar'){if(window.IGQMusic&&IGQMusic.open)IGQMusic.open();}
  else if(t.getAttribute&&t.getAttribute('data-kick'))kick(t.getAttribute('data-kick'));
 });
}

function paintPlayerList(){
 var box=document.getElementById('livePlayerList');if(!box)return;
 var st=state();var teams=st?st.teams:readSetupTeams();
 if(!host.players.filter(function(p){return !p.kicked;}).length){box.innerHTML='<p class="hint">No students have joined yet.</p>';return;}
 box.innerHTML=host.players.filter(function(p){return !p.kicked;}).map(function(p){
  var tn=teams[p.team]?teams[p.team].name:('Team '+(p.team+1));
  return '<div class="trow"><div class="tn">'+esc(p.name)+' <span class="hint">'+(p.connected?'in room':'disconnected')+' · '+esc(tn)+'</span></div>'+
   '<div class="tb"><button type="button" class="btn small ghost" data-kick="'+esc(p.id)+'">Remove</button></div></div>';
 }).join('');
}

/* ---------- student client ---------- */
var stu={peer:null,conn:null,code:'',name:'',team:0,state:null,status:'',timer:null,id:null,ntfy:null,via:'',joinSent:false};

function stuId(){
 if(stu.id)return stu.id;
 try{stu.id=g.sessionStorage.getItem('igq_live_id');}catch(e){}
 if(!stu.id){
  stu.id='s'+Math.random().toString(36).slice(2,10)+now().toString(36);
  try{g.sessionStorage.setItem('igq_live_id',stu.id);}catch(e){}
 }
 return stu.id;
}
function stuSend(msg){
 msg=Object.assign({from:stuId(),name:stu.name,team:stu.team},msg);
 if(stu.conn&&stu.conn.open){send(stu.conn,msg);return;}
 if(stu.code)ntfyPub(ntfyTopics(stu.code).up,msg);
}

function studentConnect(code,name,team){
 code=cleanCode(code);name=cleanName(name);team=+team;
 return new Promise(function(res,rej){
  if(code.length<4){rej(new Error('Type the 5-letter room code from the board.'));return;}
  if(name.length<2){rej(new Error('Type a nickname (first name or a made-up name).'));return;}
  stu.code=code;stu.name=name;stu.team=team;stu.accepted=false;stu.kicked=false;stu.status='';
  var done=false;
  function ok(via){
   if(done)return;done=true;stu.via=via;stu.status='';
   g.clearTimeout(to);
   res();
  }
  function fail(err){if(!done){done=true;rej(err);}}
  var to=g.setTimeout(function(){
   if(!done)fail(new Error('Could not reach the teacher\'s room. Check the code, keep the teacher screen open, or try again. Some school networks block live play — you can still call out answers.'));
  },12000);

  /* Relay first (HTTPS) so school networks and this classroom still work if WebRTC is blocked. */
  try{
   if(stu.ntfy)try{stu.ntfy.close();}catch(e){}
   var tops=ntfyTopics(code);
   stu.ntfy=ntfySub(tops.down,function(msg){
    if(msg&&msg.to&&msg.to!==stuId()&&msg.type!=='state')return;
    if(msg&&msg.type==='join-ok'&&(!msg.to||msg.to===stuId()||(msg.name&&normName(msg.name)===normName(stu.name)))){
     stu.accepted=true;ok('relay');
    }
    if(msg&&msg.type==='state'&&stu.joinSent){
     /* host is alive; if our name is in the roster we are in */
     var mine=(msg.players||[]).filter(function(p){return normName(p.name)===normName(stu.name);})[0];
     if(mine){stu.accepted=true;stu.team=mine.team;ok('relay');}
    }
    onStudentData(msg);
   });
   /* small delay so the websocket is up, then announce ourselves */
   g.setTimeout(function(){stu.joinSent=true;stuSend({type:'join',name:name,team:team,playerId:stuId()});},400);
  }catch(e){}

  /* PeerJS / WebRTC in parallel for a faster direct link when the network allows it. */
  if(typeof g.Peer==='function'){
   try{
    var peer=new g.Peer({secure:true,debug:0});
    peer.on('open',function(){
     var conn=peer.connect(PREFIX+code.toLowerCase(),{reliable:true});
     conn.on('open',function(){
      stu.peer=peer;stu.conn=conn;stu.via='direct';
      conn.on('data',onStudentData);
      conn.on('close',function(){stu.conn=null;if(!stu.ntfy){stu.status='disconnected';if(stu.onUpdate)stu.onUpdate();tryReconnect();}});
      send(conn,{type:'join',name:name,team:team,from:stuId()});
      ok('direct');
     });
     conn.on('error',function(){});
    });
    peer.on('error',function(){});
   }catch(e){}
  }
 });
}

function tryReconnect(){
 if(!stu.code||!stu.name||stu.kicked)return;
 g.setTimeout(function(){
  if((stu.conn&&stu.conn.open)||stu.accepted)return;
  studentConnect(stu.code,stu.name,stu.team).then(function(){if(stu.onUpdate)stu.onUpdate();}).catch(function(){});
 },1500);
}

function onStudentData(msg){
 if(!msg||typeof msg!=='object')return;
 if(msg.to&&msg.to!==stuId()&&msg.type!=='state')return;
 if(msg.type==='join-ok'){stu.accepted=true;if(msg.team!=null)stu.team=msg.team;if(msg.name)stu.name=msg.name;}
 if(msg.type==='join-err'){if(!msg.to||msg.to===stuId()){stu.status=msg.message;stu.accepted=false;}}
 if(msg.type==='kicked'){if(!msg.to||msg.to===stuId()||(msg.name&&normName(msg.name)===normName(stu.name))){stu.kicked=true;stu.status='The teacher removed you from the room.';try{stu.conn&&stu.conn.close();}catch(e){}}}
 if(msg.type==='state')stu.state=msg;
 if(msg.type==='buzz-ack')stu.myRank=msg.rank;
 if(stu.onUpdate)stu.onUpdate();
}

function studentBuzz(){
 if(!stu.accepted&&!(stu.conn&&stu.conn.open))return false;
 stuSend({type:'buzz',t:now()});
 return true;
}
function studentWager(amount){stuSend({type:'wager',amount:amount});}
function studentFinal(text){stuSend({type:'final-answer',text:text});}

/* ---------- attach to teacher page ---------- */
function attach(hooks){
 api=hooks||{};
 if(!wanted())return;
 document.body.classList.add('live-mode');
 injectChrome();
 beginHost();
 var box=document.getElementById('teamsIn');
 if(box)box.addEventListener('input',function(){if(!state())push();});
 var nt=document.getElementById('nTeams');
 if(nt)nt.addEventListener('change',function(){g.setTimeout(function(){if(!state())push();},0);});
}

g.IGQLive={
  wanted:wanted,
  active:function(){return wanted()&&host.ready;},
  attach:attach,
  push:function(){if(wanted())push();},
  onGameStart:function(){host.order=[];host.tried={};host.buzzOpen=false;host.buzzLocked=true;/* collect wagers later */push();},
  onOpenClue:function(){openBuzzers(true);paintHost();paintBuzzStage();},
  onCloseClue:function(){host.buzzOpen=false;host.buzzLocked=true;host.order=[];host.tried={};push();},
  onFinal:function(){host.buzzOpen=false;host.buzzLocked=true;push();},
  answeringTeam:answeringTeam,
  stealQueue:remainingTeams,
  markTried:markTried,
  reopenExceptTried:reopenExceptTried,
  anyoneLeft:anyoneLeft,
  onResolved:function(){host.buzzOpen=false;host.buzzLocked=true;push();paintBuzzStage();},
  decorateTeam:decorateTeam,
  kick:kick,
  studentConnect:studentConnect,
  studentBuzz:studentBuzz,
  studentHelp:function(kind){stuSend({type:'help',kind:kind==='bank'?'bank':'hint'});},
  studentWager:studentWager,
  studentSetTeam:function(team){stu.team=+team;stuSend({type:'set-team',team:+team});},
  studentFinal:studentFinal,
  getStudent:function(){return stu;},
  setStudentHandler:function(fn){stu.onUpdate=fn;},
  cleanCode:cleanCode,
  cleanName:cleanName,
  joinUrl:joinUrl,
  playUrl:playUrl,
  displayPlayUrl:displayPlayUrl,
  displayPlayUrlSoft:displayPlayUrlSoft,
  MAX_PLAYERS:MAX_PLAYERS
};
})(typeof window!=='undefined'?window:globalThis);
