/* Il Gran Quiz — spiral boards, course levels, and the teacher question editor. */
(function(g){
 var LS='igq_bank_edits1';
 var ORDER=['1','2','3','4','ap'];
 var SHORT={ '1':'L1', '2':'L2', '3':'L3', '4':'L4', 'ap':'AP' };
 var LABELS={ '1':'Level 1', '2':'Level 2', '3':'Level 3', '4':'Level 4', 'ap':'AP' };
 var SRCNAME={ boh:'Boh', quiz:'Il Gran Quiz', midterm:'Italian 2 midterm', tabellone:'Il Tabellone', draft:'Draft', custom:'Your question' };

 function courses(){ return g.IGQ_COURSES || []; }
 function rawBank(){ return (g.IGQ_BANK || []).slice(); }
 function rank(lv){ var i=ORDER.indexOf(String(lv)); return i<0?0:i; }
 function short(lv){ return SHORT[lv]||('L'+lv); }
 function label(lv){ return LABELS[lv]||('Level '+lv); }

 function loadEdits(){
  try{
   var e=JSON.parse(localStorage.getItem(LS)||'null');
   if(!e||typeof e!=='object')e={};
   e.hidden=e.hidden||{};
   e.approved=e.approved||{};
   e.patched=e.patched||{};
   e.custom=Array.isArray(e.custom)?e.custom:[];
   return e;
  }catch(err){ return {hidden:{},approved:{},patched:{},custom:[]}; }
 }
 function saveEdits(e){ try{ localStorage.setItem(LS, JSON.stringify(e)); }catch(err){} }

 function applyOne(cl, e){
  if(!cl)return null;
  if(e.hidden[cl.id])return null;
  var o=Object.assign({}, cl);
  if(e.patched[cl.id]){
   var p=e.patched[cl.id];
   ['q','a','h','cat','lv'].forEach(function(k){ if(p[k]!=null&&p[k]!=='')o[k]=p[k]; });
   if(p.w)o.w=p.w;
   if(p.hidden)return null;
  }
  if(o.draft && !e.approved[cl.id]) return null; // drafts stay off the board until approved
  o.srcLevel=o.lv;
  return o;
 }

 function allEffective(){
  var e=loadEdits();
  var out=[];
  rawBank().forEach(function(cl){
   var o=applyOne(cl,e);
   if(o)out.push(o);
  });
  e.custom.forEach(function(cl){
   if(!cl||e.hidden[cl.id])return;
   var o=Object.assign({},cl);
   o.src=o.src||'custom';
   o.srcLevel=o.lv;
   o.draft=false;
   out.push(o);
  });
  return out;
 }

 function shuffle(arr){
  var a=arr.slice();
  for(var i=a.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=a[i];a[i]=a[j];a[j]=t; }
  return a;
 }
 function pickN(arr,n){ return shuffle(arr).slice(0, Math.max(0,n)); }

 var ARTICLES=['il','lo','la','l','i','gli','le','un','uno','una'];
 function normKey(s){
  return String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
   .replace(/[’'`«»“”]/g,"'").replace(/\bl'/g,'l ').replace(/\bun'/g,'un ')
   .replace(/[^a-z0-9' ]+/g,' ').replace(/\s+/g,' ').trim();
 }
 function styleOf(q){
  q=String(q||'');
  if(/come si dice/i.test(q)) return 'come';
  if(/che cosa significa|what does|in inglese/i.test(q)) return 'significa';
  if(/quale articolo|articolo (va|si)|indefinite article|definite article/i.test(q)) return 'articolo';
  if(/coniug|presente di|imperfetto di|passato prossimo di/i.test(q)) return 'conj';
  if(/come si chiama|chi è|che cos'è/i.test(q)) return 'chiama';
  if(/_{2,}|completa:/i.test(q)) return 'blank';
  if(/vero o falso|true or false/i.test(q)) return 'tf';
  return 'other';
 }
 function coreOf(answer){
  var ts=normKey(answer).split(' ').filter(Boolean);
  while(ts.length && ARTICLES.indexOf(ts[0])>=0) ts.shift();
  return ts.join(' ');
 }
 function nounFromQuestion(q){
  q=q||'';
  var m=/(the\s*\+\s*)([A-Za-zÀ-ÿ'’]+)/i.exec(q);
  if(m) return normKey(m[2]);
  m=/_{2,}\s+([A-Za-zÀ-ÿ'’]+)/.exec(q);
  if(m) return normKey(m[1]);
  m=/([A-Za-zÀ-ÿ'’]+)\s+_{2,}/.exec(q);
  if(m) return normKey(m[1]);
  m=/goes with\s+[«"]?([A-Za-zÀ-ÿ'’]+)/i.exec(q);
  if(m) return normKey(m[1]);
  return '';
 }
 function targetKeys(cl){
  cl=cl||{};
  var q=cl.q||'', a=cl.a||'', keys=[], na=normKey(a);
  if(na) keys.push('A:'+na);
  var co=coreOf(a);
  var nTok=na?na.split(' ').filter(Boolean).length:0;
  if(co && nTok<=4 && co.split(' ').length<=2 && co.length>=3) keys.push('C:'+co);
  var nq=nounFromQuestion(q);
  if(nq && nq.length>=3) keys.push('N:'+nq);
  var m=/come si dice\s*«([^»]+)»/i.exec(q) || /come si dice\s*[“"]([^”"]+)[”"]/i.exec(q);
  if(m){
   var ev=normKey(m[1]);
   if(ev) keys.push('E:'+ev);
   ['the ','a ','an '].forEach(function(art){ if(ev.indexOf(art)===0){ var ev2=ev.slice(art.length); if(ev2) keys.push('E:'+ev2); } });
  }
  return keys;
 }
 function hasUsedTarget(cl, usedT){
  return targetKeys(cl).some(function(k){ return usedT[k]; });
 }
 function markTargets(cl, usedT){
  targetKeys(cl).forEach(function(k){ usedT[k]=1; });
 }


 function pickSpread(earlier, n){
  if(n<=0)return [];
  var bags={};
  earlier.forEach(function(c){ (bags[c.lv]||(bags[c.lv]=[])).push(c); });
  var keys=Object.keys(bags).sort(function(a,b){return rank(b)-rank(a);}); // nearer levels first
  keys.forEach(function(k){ bags[k]=shuffle(bags[k]); });
  var out=[], i=0;
  while(out.length<n){
   var progressed=false;
   for(var k=0;k<keys.length && out.length<n;k++){
    var bag=bags[keys[(i+k)%keys.length]];
    if(bag && bag.length){ out.push(bag.shift()); progressed=true; }
   }
   if(!progressed)break;
   i++;
  }
  return out;
 }

 var FALLBACK_FINALS={
  '1':{cat:'Presentazioni',q:'Come si dice «My name is Luca and I am fifteen»?',a:'Mi chiamo Luca e ho quindici anni',h:'Use avere for age.',lv:'1'},
  '2':{cat:'La mia vita',q:'Come si dice «I like to eat pizza with my friends»?',a:'Mi piace mangiare la pizza con i miei amici',h:'',lv:'2'},
  '3':{cat:'I tempi',q:'«Quando ero piccolo/a, io ____ (giocare) in giardino.»',a:'giocavo',h:'Imperfetto for a past habit.',lv:'3'},
  '4':{cat:'Dante',q:'Come si chiama il poema di Dante diviso in Inferno, Purgatorio e Paradiso?',a:'la Divina Commedia',h:'Dante Alighieri.',lv:'4'},
  'ap':{cat:'Storia italiana',q:'Il 2 giugno 1946 quale forma di Stato prevalse, e quale festa nazionale ricorda quella data?',a:'la Repubblica; la Festa della Repubblica',h:'Italy’s national holiday falls on the second of June, the day the form of government was chosen.',lv:'ap'}
 };

 function toClue(cl){
  return {
   q:cl.q, a:cl.a, h:cl.h||'', w:cl.w||[],
   srcLevel:cl.lv||cl.srcLevel, src:cl.src||'', draft:!!cl.draft, id:cl.id||'',
   alts:[]
  };
 }


 function bandOf(c){
  var d=parseInt(c && c.diff,10); if(!d||d<1)d=2; if(d>5)d=5; return d;
 }
 function pickClimb(bag, playLv, still, usedT){
  // One clue per difficulty band when possible, so 100→500 actually climbs.
  // Skip clues whose target word/answer is already on the board, and vary question styles.
  usedT=usedT||{};
  var bands={1:[],2:[],3:[],4:[],5:[]};
  (bag||[]).forEach(function(c){ bands[bandOf(c)].push(c); });
  [1,2,3,4,5].forEach(function(d){ bands[d]=shuffle(bands[d]); });
  function takePref(list, used, lastStyle, allowUsedTarget){
   var passes=[
    function(c){ return !used[c.id] && !hasUsedTarget(c, usedT) && lastStyle && styleOf(c.q)!==lastStyle; },
    function(c){ return !used[c.id] && !hasUsedTarget(c, usedT); },
    function(c){ return !used[c.id] && allowUsedTarget; }
   ];
   var p,i,c;
   for(p=0;p<passes.length;p++){
    if(still.cur>0){
     for(i=0;i<list.length;i++){ c=list[i]; if(passes[p](c) && c.lv===playLv){ still.cur--; return c; } }
    }
    if(still.old>0){
     for(i=0;i<list.length;i++){ c=list[i]; if(passes[p](c) && c.lv!==playLv){ still.old--; return c; } }
    }
    for(i=0;i<list.length;i++){ c=list[i]; if(passes[p](c)) return c; }
   }
   return null;
  }
  var chosen=[], used={}, lastStyle='';
  [1,2,3,4,5].forEach(function(d){
   if(chosen.length>=5)return;
   var c=takePref(bands[d], used, lastStyle, false);
   if(c){ chosen.push(c); used[c.id]=1; markTargets(c, usedT); lastStyle=styleOf(c.q); }
  });
  if(chosen.length<5){
   var rest=bag.filter(function(c){ return !used[c.id]; }).sort(function(a,b){ return bandOf(a)-bandOf(b); });
   rest.forEach(function(c0){
    if(chosen.length>=5)return;
    var c=takePref([c0], used, lastStyle, false);
    if(c){ chosen.push(c); used[c.id]=1; markTargets(c, usedT); lastStyle=styleOf(c.q); }
   });
  }
  // last resort: fill the column even if a target repeats, rather than leave a hole
  if(chosen.length<5){
   var rest2=bag.filter(function(c){ return !used[c.id]; }).sort(function(a,b){ return bandOf(a)-bandOf(b); });
   rest2.forEach(function(c0){
    if(chosen.length>=5)return;
    var c=takePref([c0], used, lastStyle, true);
    if(c){ chosen.push(c); used[c.id]=1; markTargets(c, usedT); lastStyle=styleOf(c.q); }
   });
  }
  chosen.sort(function(a,b){ return bandOf(a)-bandOf(b); });
  return chosen.slice(0,5);
 }

 function build(playLv){
  playLv=String(playLv||'2');
  if(ORDER.indexOf(playLv)<0)playLv='2';
  var vis=allEffective().filter(function(c){ return rank(c.lv)<=rank(playLv); });
  var pool=vis.filter(function(c){ return !c.fin; });
  var fins=vis.filter(function(c){ return c.fin; });
  var current=pool.filter(function(c){ return c.lv===playLv; });
  var earlier=pool.filter(function(c){ return c.lv!==playLv; });
  var need=30;
  var nCur = playLv==='1' ? need : Math.round(need*0.65);
  nCur=Math.min(nCur, current.length);
  var nOld=Math.min(need-nCur, earlier.length);
  if(nCur+nOld<need){
   // fill leftover from whichever side still has items
   var extra=need-(nCur+nOld);
   if(current.length>nCur){ nCur=Math.min(current.length, nCur+extra); extra=need-(nCur+nOld); }
   if(extra>0 && earlier.length>nOld) nOld=Math.min(earlier.length, nOld+extra);
  }
  var picked=pickN(current,nCur).concat(pickSpread(earlier,nOld));

  // Category bags from the full visible pool (so we can top up a category)
  var bags={};
  pool.forEach(function(c){ (bags[c.cat]||(bags[c.cat]=[])).push(c); });
  Object.keys(bags).forEach(function(k){ bags[k]=shuffle(bags[k]); });

  // Prefer categories that appeared in the mix, with enough depth
  var score={};
  picked.forEach(function(c){ score[c.cat]=(score[c.cat]||0)+1+(c.lv===playLv?2:0); });
  var catNames=Object.keys(bags).filter(function(k){ return bags[k].length>=3; });
  if(catNames.length<6){
   catNames=Object.keys(bags).sort(function(a,b){ return bags[b].length-bags[a].length; }).slice(0,6);
  }else{
   catNames.sort(function(a,b){ return (score[b]||0)-(score[a]||0) || bags[b].length-bags[a].length; });
   catNames=catNames.slice(0,6);
   // Add a review-leaning category only when the other five can still supply the current-level quota
   if(playLv!=='1'){
    var review=Object.keys(bags).filter(function(k){
     return bags[k].length>=3 && bags[k].filter(function(c){return c.lv!==playLv;}).length>=3 && catNames.indexOf(k)<0;
    });
    function currentCount(names){
     return names.reduce(function(n,k){ return n+bags[k].filter(function(c){return c.lv===playLv;}).length; },0);
    }
    for(var r=0;r<2 && review.length;r++){
      var trial=catNames.slice(0,6);
      var slot=trial.length-1-r; if(slot<0)break;
      trial[slot]=review[r];
      trial=trial.filter(function(v,i,a){ return a.indexOf(v)===i; });
      if(currentCount(trial)>=nCur) catNames=trial;
    }
    catNames=catNames.filter(function(v,i,a){ return a.indexOf(v)===i; }).slice(0,6);
    while(catNames.length<6){
     var more=Object.keys(bags).filter(function(k){ return catNames.indexOf(k)<0; })[0];
     if(!more)break;
     catNames.push(more);
    }
   }
  }

  var used={};
  var usedT={};
  picked.forEach(function(c){ used[c.id]=1; });
  var stillNeedCur=nCur, stillNeedOld=nOld;
  function takeFrom(list, wantLv, n, chosen){
   var out=[];
   list.forEach(function(c){
    if(out.length>=n)return;
    if(chosen.concat(out).some(function(x){return x.id===c.id;}))return;
    if(wantLv==='cur' && c.lv!==playLv)return;
    if(wantLv==='old' && c.lv===playLv)return;
    out.push(c);
   });
   return out;
  }
  var cats=catNames.map(function(name){
   var bag=(bags[name]||[]).slice();
   var still={ cur:stillNeedCur, old:stillNeedOld };
   var chosen=pickClimb(bag, playLv, still, usedT);
   stillNeedCur=still.cur; stillNeedOld=still.old;
   while(chosen.length<5){
    var lastStyle=chosen.length?styleOf(chosen[chosen.length-1].q):'';
    var fill=pool.filter(function(c){
     return !chosen.some(function(x){return x.id===c.id;}) && !hasUsedTarget(c, usedT) && styleOf(c.q)!==lastStyle;
    })[0] || pool.filter(function(c){
     return !chosen.some(function(x){return x.id===c.id;}) && !hasUsedTarget(c, usedT);
    })[0] || pool.filter(function(c){
     return !chosen.some(function(x){return x.id===c.id;});
    })[0];
    if(!fill)break;
    chosen.push(fill);
    markTargets(fill, usedT);
   }
   chosen.forEach(function(c){ used[c.id]=1; });
   return { name:name, clues:chosen.map(toClue) };
  });

  // If we somehow have fewer than 6 cats, pad with generic leftovers
  while(cats.length<6){
   var leftovers=pool.filter(function(c){ return !used[c.id] && !hasUsedTarget(c, usedT); }).slice(0,5);
   if(leftovers.length<5) leftovers=pool.filter(function(c){ return !used[c.id]; }).slice(0,5);
   if(!leftovers.length)break;
   leftovers.forEach(function(c){ used[c.id]=1; markTargets(c, usedT); });
   cats.push({ name:'Ripasso', clues:leftovers.map(toClue) });
  }

  var final=null;
  var prefer=shuffle(fins.filter(function(c){ return c.lv===playLv; }));
  if(!prefer.length) prefer=shuffle(fins);
  if(prefer.length) final={ cat:prefer[0].cat, q:prefer[0].q, a:prefer[0].a, h:prefer[0].h||'', srcLevel:prefer[0].lv };
  else {
   var fb=FALLBACK_FINALS[playLv]||FALLBACK_FINALS['2'];
   final={ cat:fb.cat, q:fb.q, a:fb.a, h:fb.h||'', srcLevel:fb.lv };
  }

  var nFromCur=0, nTot=0, mix={};
  cats.forEach(function(c){ c.clues.forEach(function(cl){ nTot++; if(cl.srcLevel===playLv)nFromCur++; mix[cl.srcLevel]=(mix[cl.srcLevel]||0)+1; }); });

  return {
   name:'Spiral review',
   course:playLv,
   spiral:true,
   cats:cats,
   final:final,
   mix:mix,
   currentShare: nTot? Math.round(100*nFromCur/nTot):100
  };
 }

 /* ---------- setup picker ---------- */
 var selected='2';
 function currentPick(){
  var el=document.querySelector('.course-picks [aria-pressed="true"]');
  return (el && el.getAttribute('data-clevel')) || selected || '2';
 }
 function setPick(lv){
  selected=String(lv||'2');
  document.querySelectorAll('.course-picks [data-clevel]').forEach(function(b){
   b.setAttribute('aria-pressed', b.getAttribute('data-clevel')===selected ? 'true':'false');
  });
 }
 function pickerHTML(id){
  var buttons=ORDER.map(function(lv){
   return '<button type="button" class="cbtn" data-clevel="'+lv+'" aria-pressed="'+(lv==='2'?'true':'false')+'"><span class="cshort">'+short(lv)+'</span><span class="clabel">'+label(lv)+'</span></button>';
  }).join('');
  return '<div class="field course-field" id="'+id+'"><label>Which level is this class?</label>'+
   '<div class="course-picks">'+buttons+'</div>'+
   '<div class="course-blurb" id="'+id+'Blurb">The board is mostly this level, plus a little spiral review from earlier levels. Each clue shows a small level badge.</div></div>';
 }
 function hookPicker(root){
  if(!root)return;
  root.addEventListener('click', function(e){
   var b=e.target.closest('[data-clevel]'); if(!b)return;
   setPick(b.getAttribute('data-clevel'));
   var blurbs=document.querySelectorAll('.course-blurb');
   var c=(courses().filter(function(x){return x.id===selected;})[0]);
   var msg=c? (c.blurb+' The board is mostly this level, plus a little spiral review from earlier levels.') : '';
   blurbs.forEach(function(el){ el.textContent=msg; });
  });
 }
 function fillBoardSelects(){
  function fill(sel, includeStudent){
   if(!sel)return;
   var keep=sel.value;
   var opts=[];
   opts.push({value:'spiral', text:'Spiral review (new mix each game)'});
   (window.data && data.boards ? data.boards : []).forEach(function(b,i){
    opts.push({value:String(i), text:'Classic: '+b.name});
   });
   sel.innerHTML=opts.map(function(o){ return '<option value="'+o.value+'">'+o.text+'</option>'; }).join('');
   if(keep && [].some.call(sel.options, function(o){ return o.value===keep; })) sel.value=keep;
   else sel.value='spiral';
  }
  fill(document.getElementById('boardSel'));
  fill(document.getElementById('sBoardSel'));
 }
 function installPickers(){
  var setupCard=document.querySelector('#setup .card');
  if(setupCard && !document.getElementById('courseField')){
   var wrap=document.createElement('div');
   wrap.innerHTML=pickerHTML('courseField');
   setupCard.insertBefore(wrap.firstChild, setupCard.firstChild);
   hookPicker(setupCard);
  }
  var stu=document.getElementById('stuSetup');
  if(stu){
   var sc=stu.querySelector('.card');
   if(sc && !document.getElementById('sCourseField')){
    var w=document.createElement('div');
    w.innerHTML=pickerHTML('sCourseField');
    sc.insertBefore(w.firstChild, sc.firstChild);
    hookPicker(sc);
   }
  }
  setPick('2');
  fillBoardSelects();
 }

 /* ---------- editor ---------- */
 function goScreen(id){
  document.querySelectorAll('.screen').forEach(function(x){ x.classList.remove('on'); });
  var el=document.getElementById(id); if(el) el.classList.add('on');
  window.scrollTo(0,0);
 }
 function esc(s){ return String(s==null?'':s).replace(/[&<>"]/g, function(c){ return ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]); }); }

 function ensureEditor(){
  if(document.getElementById('bankscr'))return;
  var s=document.createElement('section');
  s.className='screen';
  s.id='bankscr';
  s.innerHTML=
   '<div class="top"><div><h2>Level questions</h2><div class="sub" id="bankSub">Approve drafts, hide a question, or paste your own. Saved on this computer. Export a copy to keep it.</div></div>'+
   '<div class="row"><button class="btn" id="bankBack">Back</button></div></div>'+
   '<div class="card" style="max-width:980px;margin:12px auto 24px">'+
   '<div class="course-picks" id="bankTabs"></div>'+
   '<p class="hint" id="bankStats"></p>'+
   '<div class="row" style="flex-wrap:wrap;gap:8px;margin:10px 0">'+
   '<button class="btn ghost" id="bankExport">Export questions</button>'+
   '<button class="btn ghost" id="bankImportBtn">Import questions</button>'+
   '<input type="file" id="bankImport" accept="application/json,.json" hidden>'+
   '</div>'+
   '<h3 style="margin:18px 0 8px;color:var(--gold);font-family:Oswald,sans-serif">Add or paste your own</h3>'+
   '<div class="field"><label for="newCat">Category</label><input id="newCat" maxlength="40" placeholder="e.g. Verbi -are"></div>'+
   '<div class="field"><label for="newQ">Question</label><textarea id="newQ" rows="2" maxlength="300" placeholder="The clue students will see"></textarea></div>'+
   '<div class="field"><label for="newA">Answer</label><input id="newA" maxlength="160"></div>'+
   '<div class="field"><label for="newH">Hint (optional)</label><input id="newH" maxlength="160"></div>'+
   '<div class="field"><label for="newW">Wrong choices, comma-separated (optional)</label><input id="newW" maxlength="200" placeholder="parli, parla"></div>'+
   '<button class="btn" id="bankAdd">Add to this level</button>'+
   '<div class="field" style="margin-top:16px"><label for="pasteBox">Or paste several at once (one per line: Category | Question | Answer | Hint)</label>'+
   '<textarea id="pasteBox" rows="5" placeholder="Verbi -are | Io + parlare | parlo | io → -o"></textarea></div>'+
   '<button class="btn ghost" id="bankPaste">Add pasted questions</button>'+
   '<div class="err" id="bankErr"></div>'+
   '<h3 style="margin:22px 0 8px;color:var(--gold);font-family:Oswald,sans-serif">Questions in this level</h3>'+
   '<div id="bankList"></div>'+
   '</div>';
  document.body.appendChild(s);
  document.getElementById('bankBack').addEventListener('click', function(){
   goScreen(g.IGQLevels._back==='boardscr'?'boardscr':'setup');
  });
  document.getElementById('bankExport').addEventListener('click', exportEdits);
  document.getElementById('bankImportBtn').addEventListener('click', function(){ document.getElementById('bankImport').click(); });
  document.getElementById('bankImport').addEventListener('change', importEdits);
  document.getElementById('bankAdd').addEventListener('click', addOne);
  document.getElementById('bankPaste').addEventListener('click', addPaste);
  var tabs=document.getElementById('bankTabs');
  tabs.innerHTML=ORDER.map(function(lv){
   return '<button type="button" class="cbtn" data-banklv="'+lv+'"><span class="cshort">'+short(lv)+'</span><span class="clabel">'+label(lv)+'</span></button>';
  }).join('');
  tabs.addEventListener('click', function(e){
   var b=e.target.closest('[data-banklv]'); if(!b)return;
   g.IGQLevels._editLv=b.getAttribute('data-banklv');
   paintEditor();
  });
  document.getElementById('bankList').addEventListener('click', onListClick);
 }

 function editorPinOk(){
  var need=null;
  try{ if(window.state && state.pin && (state.mode==='class'||state.mode==='student')) need=String(state.pin); }catch(e){}
  if(!need) return true;
  var typed=window.prompt('Enter the teacher PIN to edit questions.');
  return typed!=null && String(typed)===need;
 }

 function openEditor(back){
  if(!editorPinOk())return;
  ensureEditor();
  g.IGQLevels._back=back||'setup';
  g.IGQLevels._editLv=g.IGQLevels._editLv||currentPick();
  paintEditor();
  goScreen('bankscr');
 }

 function listFor(lv){
  var e=loadEdits();
  var rows=[];
  rawBank().forEach(function(cl){
   if(cl.lv!==lv)return;
   var hidden=!!e.hidden[cl.id] || !!(e.patched[cl.id]&&e.patched[cl.id].hidden);
   var approved=!!e.approved[cl.id];
   var p=e.patched[cl.id];
   rows.push({
    id:cl.id, cat:(p&&p.cat)||cl.cat, q:(p&&p.q)||cl.q, a:(p&&p.a)||cl.a,
    h:(p&&p.h!=null)?p.h:cl.h, src:cl.src, draft:!!cl.draft, hidden:hidden,
    approved:approved, custom:false
   });
  });
  e.custom.forEach(function(cl){
   if(cl.lv!==lv)return;
   rows.push({ id:cl.id, cat:cl.cat, q:cl.q, a:cl.a, h:cl.h||'', src:'custom', draft:false, hidden:!!e.hidden[cl.id], approved:true, custom:true });
  });
  rows.sort(function(a,b){
   if(a.draft!==b.draft) return a.draft?-1:1;
   if(a.hidden!==b.hidden) return a.hidden?1:-1;
   return String(a.cat).localeCompare(String(b.cat)) || String(a.q).localeCompare(String(b.q));
  });
  return rows;
 }

 function paintEditor(){
  var lv=g.IGQLevels._editLv||'2';
  document.querySelectorAll('#bankTabs [data-banklv]').forEach(function(b){
   b.setAttribute('aria-pressed', b.getAttribute('data-banklv')===lv?'true':'false');
  });
  var rows=listFor(lv);
  var drafts=rows.filter(function(r){ return r.draft && !r.approved && !r.hidden; }).length;
  var hidden=rows.filter(function(r){ return r.hidden; }).length;
  var live=rows.filter(function(r){ return !r.hidden && (!r.draft || r.approved); }).length;
  document.getElementById('bankStats').textContent=
    live+' questions in play for '+label(lv)+' · '+drafts+' drafts waiting for approval · '+hidden+' hidden. Drafts stay off the board until you approve them.';
  var box=document.getElementById('bankList');
  box.innerHTML=rows.map(function(r){
   var tags='';
   tags+='<span class="src-badge">'+short(lv)+'</span> ';
   if(r.src && r.src!=='draft') tags+='<span class="src-tag">'+esc(SRCNAME[r.src]||r.src)+'</span> ';
   if(r.draft && !r.approved) tags+='<span class="draft-tag">Draft</span> ';
   if(r.hidden) tags+='<span class="hidden-tag">Hidden</span> ';
   var actions='';
   if(r.draft && !r.approved) actions+='<button class="btn small" data-act="approve" data-id="'+esc(r.id)+'">Approve</button>';
   actions+='<button class="btn small ghost" data-act="'+(r.hidden?'show':'hide')+'" data-id="'+esc(r.id)+'">'+(r.hidden?'Show':'Hide')+'</button>';
   if(r.custom) actions+='<button class="btn small ghost" data-act="delete" data-id="'+esc(r.id)+'">Delete</button>';
   return '<div class="bank-row'+(r.hidden?' is-hidden':'')+(r.draft&&!r.approved?' is-draft':'')+'">'+
    '<div class="bank-meta">'+tags+'<strong>'+esc(r.cat)+'</strong></div>'+
    '<div class="bank-q">'+esc(r.q)+'</div>'+
    '<div class="bank-a">Answer: '+esc(r.a)+'</div>'+
    '<div class="bank-acts">'+actions+'</div></div>';
  }).join('') || '<p class="hint">No questions in this level yet. Paste some above.</p>';
 }

 function onListClick(e){
  var b=e.target.closest('[data-act]'); if(!b)return;
  var id=b.getAttribute('data-id'), act=b.getAttribute('data-act');
  var ed=loadEdits();
  if(act==='approve'){ ed.approved[id]=true; delete ed.hidden[id]; }
  if(act==='hide'){ ed.hidden[id]=true; }
  if(act==='show'){ delete ed.hidden[id]; }
  if(act==='delete'){ ed.custom=ed.custom.filter(function(c){ return c.id!==id; }); delete ed.hidden[id]; }
  saveEdits(ed);
  paintEditor();
 }

 function addCustom(lv, cat, q, a, h, w){
  cat=(cat||'Le mie domande').trim(); q=(q||'').trim(); a=(a||'').trim();
  if(!q||!a) return 'Each question needs a question and an answer.';
  var ed=loadEdits();
  var id='u'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
  ed.custom.push({ id:id, lv:lv, cat:cat, q:q, a:a, h:(h||'').trim(), w:w||[], src:'custom', draft:false, fin:false, diff:2 });
  saveEdits(ed);
  return '';
 }
 function addOne(){
  var err=document.getElementById('bankErr'); err.textContent='';
  var w=(document.getElementById('newW').value||'').split(',').map(function(s){return s.trim();}).filter(Boolean);
  var msg=addCustom(g.IGQLevels._editLv||'2', document.getElementById('newCat').value, document.getElementById('newQ').value, document.getElementById('newA').value, document.getElementById('newH').value, w);
  if(msg){ err.textContent=msg; return; }
  document.getElementById('newQ').value='';
  document.getElementById('newA').value='';
  document.getElementById('newH').value='';
  document.getElementById('newW').value='';
  paintEditor();
 }
 function addPaste(){
  var err=document.getElementById('bankErr'); err.textContent='';
  var lines=(document.getElementById('pasteBox').value||'').split(/\n+/);
  var n=0, bad=0;
  lines.forEach(function(line){
   line=line.trim(); if(!line)return;
   var p=line.split('|').map(function(s){ return s.trim(); });
   if(p.length<3){ bad++; return; }
   var msg=addCustom(g.IGQLevels._editLv||'2', p[0], p[1], p[2], p[3]||'', []);
   if(msg) bad++; else n++;
  });
  if(!n && bad) err.textContent='Could not read those lines. Use: Category | Question | Answer | Hint';
  else if(n) document.getElementById('pasteBox').value='';
  if(n && bad) err.textContent='Added '+n+', skipped '+bad+' line(s).';
  paintEditor();
 }
 function exportEdits(){
  var blob=new Blob([JSON.stringify({ v:1, exported:new Date().toISOString(), edits:loadEdits(), note:'Il Gran Quiz teacher questions' }, null, 2)], {type:'application/json'});
  var a=document.createElement('a');
  a.href=URL.createObjectURL(blob);
  a.download='il-gran-quiz-questions.json';
  a.click();
  setTimeout(function(){ URL.revokeObjectURL(a.href); }, 1000);
 }
 function importEdits(ev){
  var f=ev.target.files && ev.target.files[0]; ev.target.value='';
  if(!f)return;
  var reader=new FileReader();
  reader.onload=function(){
   try{
    var data=JSON.parse(reader.result);
    var ed=data.edits||data;
    if(!ed || typeof ed!=='object') throw new Error('bad');
    var cur=loadEdits();
    // merge
    Object.assign(cur.hidden, ed.hidden||{});
    Object.assign(cur.approved, ed.approved||{});
    Object.assign(cur.patched, ed.patched||{});
    var seen={}; cur.custom.forEach(function(c){ seen[c.id]=1; });
    (ed.custom||[]).forEach(function(c){ if(c && c.id && !seen[c.id]){ cur.custom.push(c); seen[c.id]=1; } });
    saveEdits(cur);
    paintEditor();
    document.getElementById('bankErr').textContent='Imported. Review the list, then start a new game to use the changes.';
   }catch(err){
    document.getElementById('bankErr').textContent='That file could not be read. Use a file exported from this page.';
   }
  };
  reader.readAsText(f);
 }

 g.IGQTargets={ keys:targetKeys, styleOf:styleOf, hasUsed:hasUsedTarget, mark:markTargets, norm:normKey };
 g.IGQLevels={
  courses:courses, short:short, label:label, rank:rank,
  currentPick:currentPick, setPick:setPick,
  build:build, allEffective:allEffective, loadEdits:loadEdits,
  installPickers:installPickers, fillBoardSelects:fillBoardSelects,
  openEditor:openEditor, SRCNAME:SRCNAME
 };
})(window);
