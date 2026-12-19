'use strict';
const main=document.querySelector('main');
function activate(node,fn){
  node.tabIndex=0;
  node.addEventListener('click',fn);
  node.addEventListener('keydown',ev=>{
    if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();fn();}
  });
}
for(const title of main.querySelectorAll('h2')){
  title.setAttribute('aria-expanded','true');
  activate(title,()=>{
    const hide=title.getAttribute('aria-expanded')==='true';
    title.setAttribute('aria-expanded',String(!hide));
    for(let n=title.nextElementSibling;n&&!n.matches('h2,footer');n=n.nextElementSibling)
      n.classList.toggle('folded',hide);
  });
}
for(const link of document.querySelectorAll('nav a')){
  link.onclick=()=>{
    const h=document.querySelector(link.hash);
    if(h.getAttribute('aria-expanded')==='false')h.click();
    document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a===link));
  };
}
for(const table of main.querySelectorAll('table')){
  const body=table.tBodies[0],rows=Array.from(body.rows),heads=Array.from(table.tHead.rows[0].cells);
  const tools=document.createElement('div');
  tools.className='tools';
  tools.innerHTML='<input type="search" aria-label="篩選表格" placeholder="篩選表格"><button type="button">重設</button><output></output><span>點欄名排序</span>';
  table.before(tools);
  const box=tools.querySelector('input'),out=tools.querySelector('output');
  function filter(){
    let n=0;
    for(const r of rows){
      const ok=r.textContent.toLowerCase().includes(box.value.trim().toLowerCase());
      r.classList.toggle('filtered',!ok);
      if(ok)n++;
    }
    out.textContent=n+' / '+rows.length;
  }
  box.oninput=filter;
  filter();
  const collator=new Intl.Collator('zh-Hant',{numeric:true});
  heads.forEach((h,i)=>activate(h,()=>{
    const dir=h.getAttribute('aria-sort')==='ascending'?-1:1;
    heads.forEach(x=>x.removeAttribute('aria-sort'));
    h.setAttribute('aria-sort',dir===1?'ascending':'descending');
    const compare=(a,b)=>{
      const [x,y]=[a,b].map(r=>r.cells[i].textContent.trim().replace(/,/g,''));
      const num=/^[+-]?\d+(?:\.\d+)?%?$/;
      return dir*(num.test(x)&&num.test(y)?parseFloat(x)-parseFloat(y):collator.compare(x,y));
    };
    body.append(...rows.slice().sort(compare));
  }));
  tools.querySelector('button').onclick=()=>{
    body.append(...rows);box.value='';filter();heads.forEach(x=>x.removeAttribute('aria-sort'));
  };
  let saved;
  window.addEventListener('beforeprint',()=>{saved=Array.from(body.rows);body.append(...rows);});
  window.addEventListener('afterprint',()=>{if(saved)body.append(...saved);});
}
