(()=>{
'use strict';
const b=document.body, article=b.querySelector('main');
const initial=b.dataset.theme||'original';
const ui=document.createElement('div');
ui.className='reader';
ui.innerHTML=`
<div id="sheet" role="region" aria-label="閱讀選項" hidden>
<label>主題<select id="theme">
<option value="original">原始配色</option><option value="paper">紙張</option>
<option value="minimal">極簡</option><option value="blueprint">工程圖紙</option>
<option value="financial">金融</option><option value="magazine">雜誌</option></select></label>
<label>明暗<select id="mode"><option value="auto">跟隨系統</option><option value="light">淺色</option><option value="dark">深色</option></select></label>
<div class="actions"><button id="smaller" aria-label="縮小文字">A−</button><button id="reset" aria-label="重設字級">100%</button><button id="larger" aria-label="放大文字">A+</button></div>
<div class="actions"><button id="annotate" aria-pressed="false">畫重點</button><button id="clear">清除標記</button></div>
<div class="actions"><button id="png">匯出 PNG</button><button id="savepdf">列印 / PDF</button></div>
<output id="notice" aria-live="polite"></output></div>
<button id="toggle" aria-expanded="false" aria-controls="sheet">閱讀選項<span id="percent"></span></button>`;
const progress=document.createElement('div');
progress.id='progress';
b.append(progress,ui);
const $=id=>ui.querySelector('#'+id);
const tell=s=>{$('notice').textContent=s;};
function read(key,fallback){
  try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}
}
function save(key,value){
  try{localStorage.setItem(key,JSON.stringify(value));}
  catch{tell('瀏覽器未允許儲存，設定僅在本次閱讀有效。');}
}
const prefs='ep.reader.v1';
const saved=read(prefs,{});
function choose(id,value,fallback){
  $(id).value=value;
  if(!$(id).value)$(id).value=fallback;
}
choose('theme',saved.theme,initial);
choose('mode',saved.mode,'auto');
let scale=[85,100,115,130,145,160].includes(saved.scale)?saved.scale:100;
const media=matchMedia('(prefers-color-scheme:dark)');
function update(){
  const span=document.documentElement.scrollHeight-innerHeight;
  const value=span>0?Math.min(100,Math.max(0,Math.round(scrollY/span*100))):100;
  progress.style.width=value+'%';
  $('percent').textContent=value+'%';
}
function apply(store=false){
  const theme=$('theme').value,mode=$('mode').value;
  b.dataset.reader='on';b.dataset.theme=theme;
  b.dataset.dark=String(mode==='dark'||(mode==='auto'&&media.matches));
  b.style.setProperty('--reading-size',17*scale/100+'px');
  b.toggleAttribute('data-large',scale>100);
  $('reset').textContent=scale+'%';
  $('smaller').disabled=scale<=85;$('larger').disabled=scale>=160;
  if(store)save(prefs,{theme,mode,scale});
  requestAnimationFrame(update);
}
for(const t of article.querySelectorAll('table[data-index]')){
  const titles=Array.from(t.tHead.rows[0].cells,c=>c.textContent);
  for(const row of t.tBodies[0].rows)Array.from(row.cells).forEach((c,i)=>c.dataset.field=titles[i]);
}
$('theme').onchange=$('mode').onchange=()=>apply(true);
$('smaller').onclick=()=>{scale-=15;apply(true);};
$('larger').onclick=()=>{scale+=15;apply(true);};
$('reset').onclick=()=>{scale=100;apply(true);};
media.addEventListener('change',()=>apply());
addEventListener('scroll',update,{passive:true});
addEventListener('resize',update);
if(window.ResizeObserver)new ResizeObserver(update).observe(article);
apply();
function menu(open){
  $('sheet').hidden=!open;
  $('toggle').setAttribute('aria-expanded',String(open));
}
$('toggle').onclick=()=>menu($('sheet').hidden);
document.addEventListener('keydown',ev=>{
  if(ev.key==='Escape'){menu(false);$('toggle').focus();setPen(false);}
});
document.addEventListener('pointerdown',ev=>{if(!ui.contains(ev.target))menu(false);});
$('savepdf').onclick=()=>{menu(false);window.print();};

// Store only per-document character offsets, never selected text.
const blocks=Array.from(article.querySelectorAll('p,blockquote,aside,figcaption,li,td'));
let hash=2166136261;
for(const c of document.title+'|'+blocks.map(x=>x.textContent).join('|'))
  hash=Math.imul(hash^c.codePointAt(0),16777619);
const key='ep.marks.'+(hash>>>0);
let marks=read(key,[]);
if(!Array.isArray(marks))marks=[];
marks=marks.filter(m=>Array.isArray(m)&&m.length===3&&m.every(Number.isInteger));
let pen=false,pending=null;
function setPen(on){
  pending=null;pen=on;$('annotate').setAttribute('aria-pressed',String(on));
  $('toggle').firstChild.nodeValue=on?'選取段內文字':'閱讀選項';
  $('annotate').textContent=on?'結束標記':'畫重點';
}
function paint(){
  article.querySelectorAll('mark').forEach(m=>m.replaceWith(...m.childNodes));
  blocks.forEach(el=>el.normalize());
  marks.forEach((m,id)=>{
    if(!Array.isArray(m)||m.length!==3||!m.every(Number.isInteger))return;
    const [idx,start,end]=m,el=blocks[idx];
    if(!el||start<0||end<=start||end>el.textContent.length)return;
    const walk=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),nodes=[];
    while(walk.nextNode())nodes.push(walk.currentNode);
    let pos=0;
    for(const node of nodes){
      const len=node.length,lo=Math.max(0,start-pos),hi=Math.min(len,end-pos);
      if(hi>lo){
        const r=new Range();r.setStart(node,lo);r.setEnd(node,hi);
        const tag=document.createElement('mark');tag.dataset.id=id;r.surroundContents(tag);
      }
      pos+=len;
    }
  });
  $('clear').disabled=!marks.length;
}
function commit(){save(key,marks);paint();}
$('annotate').onclick=()=>{setPen(!pen);menu(false);};
$('clear').onclick=()=>{marks=[];commit();setPen(false);tell('已清除本篇標記。');};
article.addEventListener('click',ev=>{
  const tag=ev.target.closest('mark');
  if(!pen&&tag&&getSelection().isCollapsed){
    ev.preventDefault();marks.splice(Number(tag.dataset.id),1);commit();
  }
});
document.addEventListener('selectionchange',()=>{
  if(!pen)return;
  const sel=getSelection();
  if(!sel.rangeCount||sel.isCollapsed)return;
  const r=sel.getRangeAt(0);
  const idx=blocks.findIndex(el=>el.contains(r.startContainer)&&el.contains(r.endContainer));
  if(idx<0){pending=null;$('toggle').firstChild.nodeValue='請在同一段內選取';return;}
  const prefix=new Range();prefix.selectNodeContents(blocks[idx]);prefix.setEnd(r.startContainer,r.startOffset);
  $('toggle').firstChild.nodeValue='儲存標記';
  pending=[idx,prefix.toString().length,prefix.toString().length+r.toString().length];
});
$('toggle').addEventListener('click',()=>{
  if(!pen||!pending)return;
  const [idx,start,end]=pending;
  marks=marks.filter(([i,a,z])=>i!==idx||z<=start||a>=end);
  marks.push(pending);pending=null;getSelection().removeAllRanges();commit();setPen(false);menu(false);
});
paint();
// Snapshot a detached, styled copy of the visible article only.
async function exportPNG(){
  await document.fonts.ready;
  const width=article.offsetWidth,height=article.scrollHeight;
  if(!width||!height||height>16000||width*height>15000000)
    throw Error('文章過長，請改用列印或 PDF 匯出。');
  const copy=article.cloneNode(true);
  const original=[article,...article.querySelectorAll('*')],cloned=[copy,...copy.querySelectorAll('*')];
  const props=('display color background-color font-size font-weight font-family font-style line-height letter-spacing '+
    'border-top border-left border-right border-bottom border-radius padding margin text-align text-decoration '+
    'box-sizing width height max-width min-width float clear list-style-type overflow-wrap text-wrap white-space '+
    'vertical-align border-collapse table-layout gap flex grid-template-columns align-items word-break').split(' ');
  original.forEach((el,i)=>{
    const cs=getComputedStyle(el),node=cloned[i];
    for(const prop of props)node.style.setProperty(prop,cs.getPropertyValue(prop));
    if(el.matches('td[data-field]')&&b.hasAttribute('data-large')){
      const field=document.createElement('div');field.textContent=el.dataset.field;field.style.fontSize='.8em';node.prepend(field);
    }
    if(el.matches('mark')){node.style.backgroundColor='transparent';node.style.color=getComputedStyle(el.parentElement).color;}
    if(el.matches('.tools,button,script,input,select'))node.style.display='none';
    node.removeAttribute('onclick');node.removeAttribute('href');
  });
  Object.assign(copy.style,{width:width+'px',height:'auto',margin:'0',maxWidth:'none'});
  copy.querySelectorAll('.tools,button,script,input,select,.folded,.filtered').forEach(el=>el.remove());
  const bg=getComputedStyle(b).backgroundColor;
  const pad=b.hasAttribute('data-profile')?28:0;
  const w=width+2*pad,h=height+pad;
  const svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'"><foreignObject x="'+pad+'" y="0" width="'+width+'" height="'+h+'">'+new XMLSerializer().serializeToString(copy)+'</foreignObject></svg>';
  const image=new Image();
  image.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);
  await image.decode();
  const ratio=Math.min(2,16000/h,Math.sqrt(15000000/(w*h)));
  const canvas=document.createElement('canvas');
  canvas.width=Math.ceil(w*ratio);canvas.height=Math.ceil(h*ratio);
  const ctx=canvas.getContext('2d');
  ctx.scale(ratio,ratio);ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);ctx.drawImage(image,0,0);
  const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
  if(!blob)throw Error('圖片過大，請改用 PDF。');
  const a=document.createElement('a');
  a.href=URL.createObjectURL(blob);a.download=b.dataset.export+'.png';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
$('png').onclick=async()=>{
  $('png').disabled=true;tell('正在產生圖片…');
  try{await exportPNG();tell('已產生 PNG，僅含目前顯示的內容。');}
  catch(err){tell(err.message.startsWith('文章')?err.message:'這個瀏覽器無法產生 PNG，請改用 PDF。');}
  finally{$('png').disabled=false;}
};
})();
