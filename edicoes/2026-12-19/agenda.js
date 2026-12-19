'use strict';
const q=document.getElementById('agenda-search'),c=document.getElementById('agenda-city'),p=document.getElementById('agenda-period');
const norm=s=>(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function filterAgenda(){document.querySelectorAll('.agenda-row').forEach(el=>{el.hidden=!norm(el.dataset.search).includes(norm(q.value))||(c.value!==''&&el.dataset.city!==c.value)||(p.value!==''&&el.dataset.period!==p.value)});}
if(q&&c&&p){q.addEventListener('input',filterAgenda);c.addEventListener('change',filterAgenda);p.addEventListener('change',filterAgenda);filterAgenda();}

function revealSummerEvent(){
 const id=location.hash.slice(1);
 if(!id.startsWith('verao-agenda-'))return;
 const target=document.getElementById(id);
 if(target && target.hidden && q && c && p){q.value=c.value=p.value='';filterAgenda();target.scrollIntoView();}
}
window.addEventListener('hashchange',revealSummerEvent);
document.addEventListener('click',e=>{const a=e.target.closest('a');if(a&&a.hash===location.hash)revealSummerEvent();});
revealSummerEvent();
