/* Il Gran Quiz — fill in a missing English hint and 2–3 plausible word-bank distractors. */
(function(g){
 function norm(s){
  return String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’'`«»“”]/g,"'").replace(/[.,!?;:]/g,'').replace(/\s+/g,' ').trim();
 }
 function same(a,b){ return norm(a)===norm(b); }
 function uniq(list, answer){
  var out=[], seen={};
  seen[norm(answer)]=1;
  list.forEach(function(x){
   if(!x)return;
   var k=norm(x);
   if(!k||seen[k])return;
   seen[k]=1; out.push(String(x).trim());
  });
  return out;
 }

 var PERSONS=['io','tu','lui/lei','noi','voi','loro'];
 var ARE={io:'o',tu:'i','lui/lei':'a',noi:'iamo',voi:'ate',loro:'ano'};
 var ERE={io:'o',tu:'i','lui/lei':'e',noi:'iamo',voi:'ete',loro:'ono'};
 var IRE={io:'o',tu:'i','lui/lei':'e',noi:'iamo',voi:'ite',loro:'ono'};
 var IRREG={
  essere:{io:'sono',tu:'sei','lui/lei':'è',noi:'siamo',voi:'siete',loro:'sono',
          imp:{io:'ero',tu:'eri','lui/lei':'era',noi:'eravamo',voi:'eravate',loro:'erano'}},
  avere:{io:'ho',tu:'hai','lui/lei':'ha',noi:'abbiamo',voi:'avete',loro:'hanno',
         imp:{io:'avevo',tu:'avevi','lui/lei':'aveva',noi:'avevamo',voi:'avevate',loro:'avevano'}},
  andare:{io:'vado',tu:'vai','lui/lei':'va',noi:'andiamo',voi:'andate',loro:'vanno'},
  fare:{io:'faccio',tu:'fai','lui/lei':'fa',noi:'facciamo',voi:'fate',loro:'fanno'},
  stare:{io:'sto',tu:'stai','lui/lei':'sta',noi:'stiamo',voi:'state',loro:'stanno'},
  dare:{io:'do',tu:'dai','lui/lei':'dà',noi:'diamo',voi:'date',loro:'danno'},
  venire:{io:'vengo',tu:'vieni','lui/lei':'viene',noi:'veniamo',voi:'venite',loro:'vengono'},
  uscire:{io:'esco',tu:'esci','lui/lei':'esce',noi:'usciamo',voi:'uscite',loro:'escono'},
  dire:{io:'dico',tu:'dici','lui/lei':'dice',noi:'diciamo',voi:'dite',loro:'dicono'},
  bere:{io:'bevo',tu:'bevi','lui/lei':'beve',noi:'beviamo',voi:'bevete',loro:'bevono'},
  volere:{io:'voglio',tu:'vuoi','lui/lei':'vuole',noi:'vogliamo',voi:'volete',loro:'vogliono'},
  potere:{io:'posso',tu:'puoi','lui/lei':'può',noi:'possiamo',voi:'potete',loro:'possono'},
  dovere:{io:'devo',tu:'devi','lui/lei':'deve',noi:'dobbiamo',voi:'dovete',loro:'devono'},
  prendere:{io:'prendo',tu:'prendi','lui/lei':'prende',noi:'prendiamo',voi:'prendete',loro:'prendono'},
  sapere:{io:'so',tu:'sai','lui/lei':'sa',noi:'sappiamo',voi:'sapete',loro:'sanno'},
  conoscere:{io:'conosco',tu:'conosci','lui/lei':'conosce',noi:'conosciamo',voi:'conoscete',loro:'conoscono'}
 };
 var PP={
  essere:'stato', avere:'avuto', andare:'andato', fare:'fatto', stare:'stato',
  dare:'dato', venire:'venuto', uscire:'uscito', dire:'detto', bere:'bevuto',
  volere:'voluto', potere:'potuto', dovere:'dovuto', prendere:'preso',
  vedere:'visto', scrivere:'scritto', leggere:'letto', mettere:'messo',
  aprire:'aperto', chiudere:'chiuso', nascere:'nato', morire:'morto',
  parlare:'parlato', mangiare:'mangiato', studiare:'studiato', ascoltare:'ascoltato',
  comprare:'comprato', giocare:'giocato', abitare:'abitato', lavorare:'lavorato'
 };
 var AUX_ESSERE=['essere','andare','venire','uscire','stare','nascere','morire','arrivare','partire','tornare','entrare','cadere','restare','rimanere'];

 function personOf(s){
  s=norm(s);
  if(s==='io'||s==='i')return 'io';
  if(s==='tu')return 'tu';
  if(s==='lui'||s==='lei'||s==='lui/lei'||s==='lui / lei'||s==='egli'||s==='ella')return 'lui/lei';
  if(s==='noi')return 'noi';
  if(s==='voi')return 'voi';
  if(s==='loro'||s==='loro ')return 'loro';
  return null;
 }
 function endingFor(inf, person){
  if(inf.endsWith('are')) return ARE[person];
  if(inf.endsWith('ere')) return ERE[person];
  if(inf.endsWith('ire')) return IRE[person];
  return ARE[person];
 }
 function regular(inf, person){
  if(!inf||inf.length<3)return '';
  var stem=inf.slice(0,-3);
  var end=endingFor(inf, person);
  if(!end)return '';
  // -iare: tu studi / mangi (no double i); noi studiamo / mangiamo (not studiiamo)
  if(inf.endsWith('iare') && person==='tu') return stem;
  if(inf.endsWith('iare') && person==='noi') return stem+'amo';
  // -care/-gare: tu/noi add h
  if((inf.endsWith('care')||inf.endsWith('gare')) && (person==='tu'||person==='noi')) return stem+'h'+end;
  return stem+end;
 }
 function conjugate(inf, person, tense){
  inf=norm(inf);
  person=personOf(person)||person;
  var irr=IRREG[inf];
  if(tense==='imp'){
   if(irr&&irr.imp&&irr.imp[person]) return irr.imp[person];
   var stem=inf.endsWith('are')?inf.slice(0,-3):inf.endsWith('ere')||inf.endsWith('ire')?inf.slice(0,-3):inf;
   var map={io:'vo',tu:'vi','lui/lei':'va',noi:'vamo',voi:'vate',loro:'vano'};
   if(inf.endsWith('are')) return stem+map[person];
   return stem+map[person];
  }
  if(irr&&irr[person]&&tense!=='pp') return irr[person];
  if(tense==='pp'){
   var part=PP[inf]||(inf.endsWith('are')?inf.slice(0,-3)+'ato':inf.endsWith('ere')?inf.slice(0,-3)+'uto':inf.slice(0,-3)+'ito');
   var aux=AUX_ESSERE.indexOf(inf)>=0?'essere':'avere';
   var auxForm=conjugate(aux, person, 'pres');
   return auxForm+' '+part;
  }
  return regular(inf, person);
 }
 function parseConj(q){
  var m=/coniuga:\s*([^+\n]+?)\s*\+\s*([a-zàèéìòù]+)/i.exec(q);
  if(m) return {person:m[1].trim(), inf:norm(m[2]), tense:/imperfett/i.test(q)?'imp':/passato prossimo/i.test(q)?'pp':'pres'};
  m=/^(io|tu|lui\s*\/\s*lei|lui|lei|noi|voi|loro)\s*\+\s*([a-zàèéìòù]+)(?:\s*\((imperfetto|passato prossimo|presente)\))?/i.exec(q.trim());
  if(m) return {person:m[1], inf:norm(m[2]), tense:/imperfett/i.test(m[3]||q)?'imp':/passato/i.test(m[3]||q)?'pp':'pres'};
  m=/\(([^)]+)\)\s*$/.exec(q);
  var cue=m?norm(m[1]):'';
  var inf=null;
  if(/^[a-zàèéìòù]+are$|^[a-zàèéìòù]+ere$|^[a-zàèéìòù]+ire$/.test(cue)) inf=cue;
  var p=null;
  var pm=/^\s*(io|tu|lui|lei|noi|voi|loro|mia madre|mio padre|loro|voi|la professoressa|il professore)\b/i.exec(q);
  if(pm){
   var w=norm(pm[1]);
   p=personOf(w)||(/madre|padre|professor|lei/.test(w)?'lui/lei':/loro/.test(w)?'loro':null);
  }
  if(inf&&p) return {person:p, inf:inf, tense:/imperfett|quando ero|used to/i.test(q)?'imp':/ieri|passato prossimo|\bho |\bson[oa] /i.test(q)?'pp':'pres'};
  return null;
 }

 function verbTraps(inf, person, tense, answer){
  var out=[];
  PERSONS.forEach(function(p){
   if(p===person)return;
   out.push(conjugate(inf,p,tense||'pres'));
  });
  // common student mistakes
  if(inf==='avere'||answer==='ho fame'||/ fam/.test(norm(answer))){
   out.push('sono fame','è fame','ho fame'.indexOf(norm(answer))>=0?'sono fame':'ho fame');
  }
  if(inf==='essere'){
   out.push(conjugate('avere',person,'pres'));
  }
  if(inf==='avere'){
   out.push(conjugate('essere',person,'pres'));
  }
  if(tense==='pp'){
   out.push(conjugate(inf,person,'pres'));
   out.push(conjugate(inf,person,'imp'));
   var auxWrong=AUX_ESSERE.indexOf(inf)>=0?'avere':'essere';
   var part=PP[inf]||(inf.endsWith('are')?inf.slice(0,-3)+'ato':inf.slice(0,-3)+'uto');
   out.push(conjugate(auxWrong,person,'pres')+' '+part);
  }
  if(tense==='imp'){
   out.push(conjugate(inf,person,'pres'));
   out.push(conjugate(inf,person,'pp'));
  }
  // wrong regular ending on irregulars
  if(IRREG[inf] && tense==='pres') out.push(regular(inf, person));
  return uniq(out, answer);
 }

 function articleTraps(answer){
  var arts=['il','lo','la',"l'","l’",'i','gli','le','un','uno','una',"un'","un’"];
  return uniq(arts.concat(['del','della','al','alla','nel','nella']), answer);
 }

 function sentenceTraps(q, a){
  var out=[];
  var n=norm(a);
  if(/\bmi piace\b/.test(n)){
   out.push(a.replace(/Mi piace/i,'Mi piacciono').replace(/mi piace/i,'mi piacciono'));
   out.push(a.replace(/Mi piace/i,'Io piace').replace(/mi piace/i,'io piace'));
  }
  if(/\bmi piacciono\b/.test(n)){
   out.push(a.replace(/Mi piacciono/i,'Mi piace').replace(/mi piacciono/i,'mi piace'));
  }
  if(/\bho\b/.test(n) && /anni|fame|sete|freddo|caldo|paura/.test(n)){
   out.push(a.replace(/\bHo\b/,'Sono').replace(/\bho\b/,'sono'));
   if(/fame/.test(n)) out.push('Ho sete','Sono fame');
  }
  if(/\bsono\b/.test(n) && /\bdi\b/.test(n)){
   out.push(a.replace(/\bSono\b/,'Ho').replace(/\bsono\b/,'ho'));
  }
  if(/\bvado\b/.test(n)){
   out.push(a.replace(/\bVado\b/,'Vai').replace(/\bvado\b/,'vai'));
   out.push(a.replace(/\bVado a\b/i,'Vado in').replace(/\bvado a\b/,'vado in'));
  }
  // article slips inside a noun phrase
  out.push(a.replace(/\bil\b/,'lo').replace(/\bIl\b/,'Lo'));
  out.push(a.replace(/\bla\b/,'il').replace(/\bLa\b/,'Il'));
  out.push(a.replace(/\bl['’]/,"il ").replace(/\bL['’]/,'Il '));
  return uniq(out, a);
 }

 function meaningTraps(q, a){
  // other common classroom words, filtered against the answer
  var pool={
   food:['la pizza','la pasta','il panino','il gelato','il pane','il latte','la frutta','la verdura','l’acqua','il caffè'],
   school:['la scuola','l’aula','il professore','la professoressa','il libro','la penna','il quaderno','il banco','lo zaino','la materia'],
   family:['la madre','il padre','il fratello','la sorella','i nonni','la zia','lo zio','il cugino','la famiglia'],
   time:['lunedì','martedì','sabato','domenica','oggi','ieri','domani','la settimana','il fine settimana'],
   verb:['parlare','studiare','mangiare','andare','essere','avere','comprare','ascoltare']
  };
  var blob=norm(q+' '+a);
  var bag=[];
  // Only use English fillers when the clue actually asks for an English meaning.
  var meaningQ=/che cosa significa|what does|in inglese|in english/i.test(q||'');
  var english=meaningQ && /^[A-Za-z][A-Za-z \-'’?!]*$/.test(a.trim()) && !/[àèéìòù]/.test(a) && !/\b(il|lo|la|gli|le|un|una|sono|ho|ciao|mi|ti)\b/i.test(a);
  if(english) bag=['home','house','school','family','today','yesterday','book','friend','morning','bread','water','Italy','Rome'];
  else if(/pizza|pasta|cibo|mang|colazione|pranzo|cena|gelato|pane|latte/.test(blob)) bag=pool.food;
  else if(/scuol|aula|professor|libro|penna|quaderno|banco|zaino|materia|lezione/.test(blob)) bag=pool.school;
  else if(/famigl|madre|padre|fratell|sorel|nonn|zia|zio|cugino/.test(blob)) bag=pool.family;
  else if(/luned|marted|giorn|settiman|oggi|ieri|tempo|ora/.test(blob)) bag=pool.time;
  else bag=pool.school.concat(pool.family).slice(0,8);
  return uniq(bag, a);
 }

 function makeHint(cl){
  var h=(cl.h||'').trim();
  if(h) return h;
  var q=cl.q||'', a=cl.a||'';
  var parsed=parseConj(q);
  if(parsed){
   if(parsed.tense==='imp') return 'Imperfetto: used for how things were, or what someone used to do. '+parsed.person+' of '+parsed.inf+'.';
   if(parsed.tense==='pp'){
    var aux=AUX_ESSERE.indexOf(parsed.inf)>=0?'essere':'avere';
    return 'Passato prossimo: '+aux+' + the past participle of '+parsed.inf+'.';
   }
   if(parsed.inf==='essere'||parsed.inf==='avere') return 'Remember which verb you need — essere or avere — and the form for '+parsed.person+'.';
   if(parsed.inf.endsWith('are')) return 'Regular -are verb. For '+parsed.person+', the ending is -'+endingFor(parsed.inf, parsed.person)+'.';
   return 'Conjugate '+parsed.inf+' for '+parsed.person+'.';
  }
  if(/che cosa significa/i.test(q) || /what does/i.test(q)) return 'Think of the English meaning of the Italian word or phrase in quotes.';
  if(/come si dice/i.test(q)){
   if(/i like/i.test(q)) return 'One thing: mi piace. More than one: mi piacciono.';
   if(/years old|anni/i.test(q)) return 'Age uses avere, not essere: ho … anni.';
   if(/hungry|thirsty|hot|cold|scared|fame|sete|freddo|caldo|paura/i.test(q)) return 'These use avere, not essere: ho fame, ho sete, ho freddo, ho caldo, ho paura.';
   if(/from |di dove|sono di/i.test(q)) return 'Use essere + di + the place: sono di…';
   return 'Say it in Italian. Keep the article if the answer needs one.';
  }
  if(/quale articolo|definite article|indefinite/i.test(q) || /^(il|lo|la|l'|l’|i|gli|le|un|uno|una|un')$/i.test(a.trim())){
   return 'Match the article to gender, number, and the first letter of the noun (lo/gli before z, s+consonant, or gn).';
  }
  if(/imperfett|used to|quando ero/i.test(q)) return 'Imperfetto is for habits and descriptions in the past, not a single finished action.';
  if(/passato prossimo|ieri |una volta/i.test(q)) return 'Passato prossimo is for a finished action. Check whether the verb takes essere or avere.';
  if(/ausiliare/i.test(q)) return 'Most verbs take avere. Verbs of motion and essere itself take essere, and the participle agrees.';
  if(cl.cat && /andare/i.test(cl.cat||'')) return 'Andare is irregular: io vado, tu vai, lui/lei va, noi andiamo, voi andate, loro vanno.';
  if(/___/.test(q)){
   var cue=(/\(([^)]+)\)\s*$/.exec(q)||[])[1];
   if(cue) return 'The word in parentheses tells you what goes in the blank: '+cue+'.';
   return 'Read the whole sentence and fill the blank with one Italian word or short form.';
  }
  if(/dove |quando |chi |perché |quale /i.test(q)) return 'Answer with a short Italian word or phrase. Look at the question word (chi, dove, quando, quale…).';
  return 'Read the question carefully and give the expected Italian (or English, if it asks for a meaning).';
 }

 function shortWordTraps(a){
  var n=norm(a);
  if(['a','in','di','da','su','con','per','tra','fra','ad'].indexOf(n)>=0){
   return uniq(['a','in','di','da','su','con','per'], a);
  }
  if(['ci','ne','lo','la','li','le','mi','ti','si','vi'].indexOf(n)>=0){
   return uniq(['lo','la','li','le','ci','ne','mi'], a);
  }
  if(['è','e','ed','o','oppure'].indexOf(n)>=0){
   return uniq(['è','e','ed','o','ha','ho'], a);
  }
  return [];
 }
 function makeWrong(cl){
  var existing=(cl.w||[]).filter(Boolean);
  var a=cl.a||'';
  var q=cl.q||'';
  var out=existing.slice();
  var parsed=parseConj(q);
  if(parsed) out=out.concat(verbTraps(parsed.inf, personOf(parsed.person)||parsed.person, parsed.tense, a));
  if(/^(il|lo|la|l'|l’|i|gli|le|un|uno|una|un')$/.test(a.trim()) || /articolo/i.test(q)) out=out.concat(articleTraps(a));
  if(shortWordTraps(a).length) out=out.concat(shortWordTraps(a));
  if(/^\S+\s+\S+/.test(a) && a.split(/\s+/).length>=2) out=out.concat(sentenceTraps(q,a));
  // Vocab/meaning questions get same-topic distractors. Grammar items should not fall back to random nouns like "la pizza".
  var vocab=/che cosa significa|come si dice|what does|in inglese|in italiano|vocabol/i.test(q);
  // Don't pad a full-sentence answer with random vocab like «la scuola» or «la pizza».
  if(vocab && out.length<3 && a.trim().split(/\s+/).length<=3) out=out.concat(meaningTraps(q,a));
  // close lookalikes: swap a common ending
  if(/o$/.test(a) && a.length>3) out.push(a.replace(/o$/,'a'), a.replace(/o$/,'i'));
  if(/a$/.test(a) && a.length>3) out.push(a.replace(/a$/,'o'), a.replace(/a$/,'e'));
  out=uniq(out, a);
  if(out.length<3 && !vocab && a.trim().length>3) out=out.concat(meaningTraps(q,a));
  out=uniq(out, a);
  var fallback=['la pizza','il pane','la scuola','la famiglia','oggi','ieri','andare','avere'];
  if(/^(il|lo|la|l['’]|i|gli|le|un|uno|una)\s+/i.test(a.trim())) fallback=['il pane','la pizza','il libro','la casa','il caffè'];
  if(a.trim().length<=3) fallback=['a','in','di','da','con','per','su','e','è','ha'];
  fallback.forEach(function(x){ if(out.length>=3)return; if(!same(x,a)) out.push(x); });
  return out.slice(0,3);
 }

 function ensure(cl){
  if(!cl) return cl;
  var h=makeHint(cl);
  var w=makeWrong(cl);
  cl.h=h;
  cl.w=w;
  return cl;
 }

 g.IGQHelp={ ensure:ensure, makeHint:makeHint, makeWrong:makeWrong, norm:norm, conjugate:conjugate };
})(window);
