/* Shared student link (play/) and the full-screen “show students the link” card. */
(function(g){
 function siteRoot(){
  var path=g.location.pathname||'/';
  if(/\/play\/?$/i.test(path)) path=path.replace(/\/play\/?$/,'/');
  else path=path.replace(/\/[^/]+\.html$/,'/');
  if(path.charAt(0)!=='/') path='/'+path;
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
 function copyText(text,btn){
  function done(){
   if(!btn)return;
   var t=btn.getAttribute('data-label')||btn.textContent;
   btn.setAttribute('data-label',t);
   btn.textContent='Copied!';
   g.setTimeout(function(){btn.textContent=t;},1600);
  }
  if(g.navigator.clipboard&&g.navigator.clipboard.writeText){
   g.navigator.clipboard.writeText(text).then(done).catch(fallback);
  }else fallback();
  function fallback(){
   var a=document.createElement('textarea');
   a.value=text;a.setAttribute('readonly','');a.style.position='fixed';a.style.left='-9999px';
   document.body.appendChild(a);a.select();
   try{document.execCommand('copy');done();}catch(e){}
   document.body.removeChild(a);
  }
 }
 function ensureCss(){
  if(document.getElementById('igqLinkCss'))return;
  var s=document.createElement('style');s.id='igqLinkCss';
  s.textContent=
   '.igq-poster{display:none;position:fixed;inset:0;z-index:80;background:radial-gradient(ellipse at 50% -10%,#1a3bb0 0,#0e2468 38%,#050e30 80%);color:#f4f7ff;padding:18px 24px 28px;overflow:auto;text-align:center}'+
   '.igq-poster.on{display:flex;flex-direction:column;align-items:center;justify-content:center}'+
   '.igq-poster-kicker{font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#ffe38a;font-size:clamp(16px,2.2vw,26px);margin-bottom:8px}'+
   '.igq-poster-url{font-family:Oswald,Arial Narrow,Impact,sans-serif;font-size:clamp(32px,6.2vw,84px);color:#f6c744;text-shadow:0 4px 0 #8a6200,0 10px 24px rgba(0,0,0,.45);line-height:1.05;overflow-wrap:break-word;word-break:normal;max-width:96vw;margin:0 0 18px}'+
   '.igq-poster-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:28px;max-width:1100px}'+
   '.igq-poster-qr{width:min(240px,40vw);height:min(240px,40vw);background:#fff;padding:10px;border-radius:12px}'+
   '.igq-poster-qr img,.igq-poster-qr canvas{display:block;width:100%;height:100%}'+
   '.igq-poster-side{text-align:left;max-width:420px}'+
   '.igq-poster-side p{font-size:clamp(16px,2vw,22px);font-weight:700;line-height:1.4;margin:0 0 14px}'+
   '.igq-poster-acts{display:flex;flex-wrap:wrap;gap:10px}'+
   '@media (max-height:700px){.igq-poster{padding:10px 16px}.igq-poster-url{font-size:clamp(28px,6vh,64px);margin-bottom:10px}.igq-poster-qr{width:min(180px,28vh);height:min(180px,28vh)}}';
  document.head.appendChild(s);
 }
 function qrFill(node,url,size){
  if(!node)return;
  node.innerHTML='';
  size=size||220;
  if(typeof g.QRCode==='function'){
   try{new g.QRCode(node,{text:url,width:size,height:size,colorDark:'#050e30',colorLight:'#ffffff',correctLevel:g.QRCode.CorrectLevel.M});return;}catch(e){}
  }
  node.textContent=url;
 }
 function showPoster(opts){
  opts=opts||{};
  ensureCss();
  var url=playUrl(opts.code);
  var shown=displayPlayUrl();
  var dlg=document.getElementById('igqLinkPoster');
  if(!dlg){
   dlg=document.createElement('div');
   dlg.id='igqLinkPoster';
   dlg.className='igq-poster';
   dlg.setAttribute('role','dialog');
   dlg.setAttribute('aria-label','Student link');
   dlg.innerHTML=
    '<div class="igq-poster-kicker">Students: go to this page</div>'+
    '<div class="igq-poster-url" id="igqPosterUrl"></div>'+
    '<div class="igq-poster-row">'+
     '<div class="igq-poster-qr" id="igqPosterQR" aria-label="QR code for the student page"></div>'+
     '<div class="igq-poster-side">'+
      '<p>Type it on a Chromebook or laptop. For a live class game, also type the 5-letter code from the board. Or choose Practice on my own.</p>'+
      '<div class="igq-poster-acts">'+
       '<button type="button" class="btn big" id="igqPosterCopy">Copy link</button>'+
       '<button type="button" class="btn ghost big" id="igqPosterClose">Close</button>'+
      '</div>'+
     '</div>'+
    '</div>';
   document.body.appendChild(dlg);
   dlg.addEventListener('click',function(e){if(e.target===dlg)dlg.classList.remove('on');});
   document.getElementById('igqPosterClose').addEventListener('click',function(){dlg.classList.remove('on');});
   document.getElementById('igqPosterCopy').addEventListener('click',function(){copyText(url,this);});
   document.addEventListener('keydown',function(e){if(e.key==='Escape')dlg.classList.remove('on');});
  }
  document.getElementById('igqPosterUrl').textContent=shown.replace(/-/g,'\u2011').replace(/\//g,'/\u200b');
  document.getElementById('igqPosterCopy').onclick=function(){copyText(url,this);};
  qrFill(document.getElementById('igqPosterQR'),url,220);
  dlg.classList.add('on');
  var c=document.getElementById('igqPosterClose');if(c)c.focus();
 }
 g.IGQLink={siteRoot:siteRoot,playUrl:playUrl,displayPlayUrl:displayPlayUrl,showPoster:showPoster,copy:copyText};
})(typeof window!=='undefined'?window:this);
