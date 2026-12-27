document.addEventListener('DOMContentLoaded',()=>{
  let category='all';
  const search=document.querySelector('#project-search');
  const filters=[...document.querySelectorAll('[data-filter]')];
  const cards=[...document.querySelectorAll('[data-project]')];
  const empty=document.querySelector('#empty-state');
  function filter(){
    const q=(search?.value||'').trim().toLowerCase();
    let count=0;
    for(const card of cards){
      const show=(category==='all'||category===card.dataset.category)&&(!q||card.textContent.toLowerCase().includes(q));
      card.hidden=!show; if(show) count++;
    }
    if(empty)empty.hidden=count!==0;
  }
  for(const button of filters)button.addEventListener('click',()=>{
    category=button.dataset.filter;
    filters.forEach(x=>{x.classList.toggle('active',x===button);x.setAttribute('aria-pressed',String(x===button));});
    filter();
  });
  search?.addEventListener('input',filter);
});
