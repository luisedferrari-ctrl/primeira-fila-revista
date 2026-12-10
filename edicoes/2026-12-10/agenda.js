'use strict';
const q=document.getElementById('agenda-search'),c=document.getElementById('agenda-city'),p=document.getElementById('agenda-period');
const norm=s=>(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().trim();
function filterAgenda(){document.querySelectorAll('.agenda-row').forEach(el=>{el.hidden=!norm(el.dataset.search).includes(norm(q.value))||(c.value!==''&&el.dataset.city!==c.value)||(p.value!==''&&el.dataset.period!==p.value)});}
if(q&&c&&p){q.addEventListener('input',filterAgenda);c.addEventListener('change',filterAgenda);p.addEventListener('change',filterAgenda);filterAgenda();}
