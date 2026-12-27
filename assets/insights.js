(() => {
  'use strict';
  const el=document.getElementById('insights-data');
  if(!el)return;
  const data=JSON.parse(el.textContent), de=data.lang==='de', local=de?'de-DE':'en-GB';
  const tr=(a,b)=>de?a:b, fmt=n=>n==null?'—':Number(n).toLocaleString(local);
  const project=document.getElementById('insight-project'), metric=document.getElementById('insight-metric'), period=document.getElementById('insight-period');
  const canvas=document.getElementById('insight-canvas'), status=document.getElementById('insight-status'), raw=document.getElementById('insight-raw');
  const names=Object.keys(data.labels), repos=[...project.options].map(o=>({value:o.value,text:o.textContent}));
  const ranking = document.getElementById('repository-ranking');
  if (ranking) {
    const sort = ranking.querySelector('#ranking-metric');
    const span = ranking.querySelector('#ranking-period');
    const body = ranking.querySelector('tbody');
    const mobile = ranking.querySelector('.ranking-mobile');
    const entries = Array.from(body.rows, (row, index) => ({
      row, details: mobile.children[index]
    }));

    function updateRanking() {
      const byChange = sort.value.endsWith('_change');
      span.disabled = !byChange;
      const column = byChange ? sort.value + '_' + span.value : sort.value;
      const selector = '[data-column="' + column + '"]';
      for (const cell of ranking.querySelectorAll('table [data-column*="_change_"]')) {
        cell.hidden = !cell.dataset.column.endsWith('_' + span.value);
      }
      for (const header of ranking.querySelectorAll('thead th[data-column]')) {
        if (header.matches(selector)) header.setAttribute('aria-sort', 'descending');
        else header.removeAttribute('aria-sort');
      }
      for (const entry of entries) {
        const cell = entry.row.querySelector(selector);
        entry.value = cell.dataset.value === '' ? -Infinity : Number(cell.dataset.value);
        const summary = entry.details.querySelector('summary strong');
        summary.replaceChildren(...Array.from(cell.childNodes, node => node.cloneNode(true)));
        summary.querySelector('.trend-link')?.remove();
      }
      entries.sort((a, b) => b.value - a.value);
      for (const entry of entries) {
        body.append(entry.row);
        mobile.append(entry.details);
      }
    }

    sort.addEventListener('change', updateRanking);
    span.addEventListener('change', updateRanking);
    ranking.querySelector('.insight-controls').hidden = false;
    mobile.hidden = false;
    updateRanking();
  }

  const DAY=86400000;
  let previousMetric=null;
  const tooltip=document.createElement('div');
  tooltip.className='download-tooltip';
  tooltip.setAttribute('role','tooltip');
  tooltip.hidden=true;
  document.body.append(tooltip);
  let activeBar=null;
  let pointsOnChart=[];
  let pointIndex=-1;

  function hideTooltip(){
    tooltip.hidden=true;
    activeBar?.classList.remove('selected');
    activeBar=null;
  }
  function showTooltip(text,x,y){
    tooltip.textContent=text;
    tooltip.hidden=false;
    const rect=tooltip.getBoundingClientRect();
    tooltip.style.left=Math.max(8,Math.min(x-rect.width/2,innerWidth-rect.width-8))+'px';
    tooltip.style.top=(y>rect.height+12?y-rect.height-10:y+18)+'px';
  }
  document.addEventListener('pointerdown',event=>{
    if(!event.target.closest('.daily-bars, #insight-canvas'))hideTooltip();
  });
  document.addEventListener('keydown',event=>{if(event.key==='Escape')hideTooltip();});
  window.addEventListener('scroll',hideTooltip,{passive:true});
  for(const plot of document.querySelectorAll('.daily-bars')){
    const bars=[...plot.querySelectorAll('.daily-bar')];
    function select(bar){
      if(!bar)return;
      hideTooltip();
      activeBar=bar;
      bar.classList.add('selected');
      const rect=bar.getBoundingClientRect();
      showTooltip(bar.getAttribute('aria-label'),rect.left+rect.width/2,rect.top);
    }
    plot.addEventListener('pointermove',event=>{
      if(event.pointerType==='mouse')select(event.target.closest('.daily-bar'));
    });
    plot.addEventListener('pointerleave',event=>{if(event.pointerType==='mouse')hideTooltip();});
    plot.addEventListener('click',event=>select(event.target.closest('.daily-bar')));
    plot.addEventListener('focusin',event=>select(event.target.closest('.daily-bar')));
    plot.addEventListener('focusout',hideTooltip);
    plot.addEventListener('keydown',event=>{
      const index=bars.indexOf(event.target);
      const next={ArrowLeft:index-1,ArrowRight:index+1,Home:0,End:bars.length-1}[event.key];
      if(next===undefined)return;
      event.preventDefault();
      bars[Math.max(0,Math.min(next,bars.length-1))].focus();
    });
    bars.forEach((bar,index)=>bar.tabIndex=index===0?0:-1);
  }
  function showPoint(index){
    const point=pointsOnChart[index];
    if(!point)return;
    pointIndex=index;
    const rect=canvas.getBoundingClientRect();
    const day=new Date(point.ts).toLocaleDateString(local,{timeZone:'UTC'});
    const unit=metric.value.endsWith('downloads')||metric.value==='release_daily'?' Downloads':'';
    showTooltip(day+' · '+fmt(point.value)+unit,rect.left+point.x,rect.top+point.y);
  }
  function nearestPoint(event){
    if(!pointsOnChart.length)return;
    const x=event.clientX-canvas.getBoundingClientRect().left;
    let index=0;
    for(let i=1;i<pointsOnChart.length;i++){
      if(Math.abs(pointsOnChart[i].x-x)<Math.abs(pointsOnChart[index].x-x))index=i;
    }
    showPoint(index);
  }
  canvas.addEventListener('pointermove',event=>{if(event.pointerType==='mouse')nearestPoint(event);});
  canvas.addEventListener('pointerleave',event=>{if(event.pointerType==='mouse')hideTooltip();});
  canvas.addEventListener('click',nearestPoint);
  canvas.addEventListener('focus',()=>showPoint(pointsOnChart.length-1));
  canvas.addEventListener('blur',hideTooltip);
  canvas.addEventListener('keydown',event=>{
    const index={ArrowLeft:pointIndex-1,ArrowRight:pointIndex+1,Home:0,End:pointsOnChart.length-1}[event.key];
    if(index===undefined)return;
    event.preventDefault();
    showPoint(Math.max(0,Math.min(index,pointsOnChart.length-1)));
  });
  function refreshOptions(){
    const m=metric.value, old=project.value, youtube=m.startsWith('youtube_');
    if(previousMetric===m)return;
    project.replaceChildren();
    const options=youtube?[{value:'all',text:tr('Alle erfassten Videos','All tracked videos')},...data.youtube.map(v=>({value:'video:'+v.id,text:v.name}))]:
      m==='container_downloads' ? repos.filter(o=>data.containers.includes(o.value)) :
      repos.filter(o=>!(['analytics_reports','latest_downloads'].includes(m)&&o.value==='all'));
    for(const o of options){const item=document.createElement('option');item.value=o.value;item.textContent=o.text;project.append(item);}
    if(options.some(o=>o.value===old)) project.value=old;
    previousMetric=m;
  }
  function dailyMetric() {
    return metric.value === 'release_daily' || metric.value === 'star_daily';
  }
  function series(){
    const m=metric.value, repo=project.value, days=data.days;
    const youtube=m.startsWith('youtube_'), field=youtube?m.slice(8):m;
    const latest=days[days.length-1];
    if(!latest)return {rows:[],coverage:0,possible:youtube?data.youtube.length:names.length};
    // Freeze the comparison cohort to the current measured repositories. Missing
    // values in earlier days make the aggregate unavailable, not a false dip.
    const cohort=youtube?data.youtube.map(v=>v.id).filter(r=>latest.youtube?.[r]?.[field]!=null):
      names.filter(r=>latest.repos?.[r]?.[m==='release_daily'?'asset_downloads':m==='star_daily'?'stars':field]!=null);
    const limit=period.value==='all'?null:Number(period.value);
    const end=Date.parse(latest.date+'T00:00:00Z');
    const start=limit===null?-Infinity:end-(limit-1)*DAY;
    const rows=days.filter(d=>Date.parse(d.date+'T00:00:00Z')>=start).map(d=>{
      let value=null;
      if(repo==='all'){
        const vals=cohort.map(r=>youtube?d.youtube?.[r]?.[field]:d.repos?.[r]?.[field]);
        if(vals.length&&vals.every(v=>Number.isFinite(v)))value=vals.reduce((a,b)=>a+b,0);
      }else if(youtube){value=d.youtube?.[repo.slice(6)]?.[field]??null;}
      else {value=d.repos?.[repo]?.[field]??null;}
      return {date:d.date,ts:Date.parse(d.date+'T00:00:00Z'),value};
    });
    return {rows,coverage:cohort.length,possible:youtube?data.youtube.length:names.length};
  }
  function table(rows){
    raw.replaceChildren();
    if(!rows.length)return;
    const tbl=document.createElement('table'),head=tbl.createTHead().insertRow();
    for(const label of [tr('Datum (UTC)','Date (UTC)'),tr('Wert','Value')]){const th=document.createElement('th');th.textContent=label;head.append(th);}
    const body=tbl.createTBody();
    for(const r of rows.slice().reverse()){const row=body.insertRow();row.insertCell().textContent=r.date;row.insertCell().textContent=fmt(r.value);}
    raw.append(tbl);
  }
  function draw(){
    hideTooltip();
    pointsOnChart=[];
    refreshOptions();
    const {rows,coverage,possible}=series(), points=rows.filter(r=>r.value!=null), width=canvas.clientWidth||300, height=265;
    const ratio=window.devicePixelRatio||1;canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);
    const ctx=canvas.getContext('2d');if(!ctx)return;
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,width,height);
    ctx.font='12px system-ui';ctx.fillStyle='#586970';
    const note=project.value==='all'&&coverage!==undefined?tr(' · Abdeckung: ',' · Coverage: ')+coverage+'/'+possible:'';
    if(points.length===0){
      ctx.textAlign='center';ctx.fillText(tr('Noch keine Messwerte für diese Auswahl','No observations for this selection'),width/2,height/2);
      status.textContent=dailyMetric()?
        tr('Tageswerte benötigen zwei vergleichbare Messungen an aufeinanderfolgenden Tagen.','Daily counts require comparable observations on consecutive days.')+note:
        tr('Fehlende Daten bleiben leer; es wird kein Nullwert angenommen.','Missing data stays blank; zero is not assumed.')+note;
      table(rows);return;
    }
    const l=width<420?55:70,r=18,top=21,bottom=37,w=Math.max(1,width-l-r),h=height-top-bottom;
    const maxVal=Math.max(...points.map(p=>p.value)), minVal=Math.min(...points.map(p=>p.value));
    const max=Math.max(4,Math.ceil(maxVal*1.12/4)*4),min=Math.min(0,Math.floor(minVal*1.12/4)*4);
    const y=v=>top+h-(v-min)/(max-min)*h;
    let first=rows[0].ts,last=rows[rows.length-1].ts;
    const x=ts=>first===last?l+w/2:l+(ts-first)/(last-first)*w;
    pointsOnChart=points.map(point=>({...point,x:x(point.ts),y:y(point.value)}));
    ctx.textAlign='right';ctx.textBaseline='middle';
    for(let i=0;i<=4;i++){
      const v=min+(max-min)*i/4,pos=y(v);
      ctx.strokeStyle='#dce4e5';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(l,pos);ctx.lineTo(l+w,pos);ctx.stroke();ctx.fillStyle='#586970';ctx.fillText(fmt(v),l-8,pos);
    }
    ctx.strokeStyle='#007b83';ctx.lineWidth=2.4;ctx.lineJoin='round';ctx.lineCap='round';
    let prev=null;
    for(const p of rows){
      // Do not join across skipped days or null values.
      if(p.value==null){prev=null;continue;}
      if(!dailyMetric()&&prev&&p.ts-prev.ts===DAY){ctx.beginPath();ctx.moveTo(x(prev.ts),y(prev.value));ctx.lineTo(x(p.ts),y(p.value));ctx.stroke();}
      prev=p;
    }
    ctx.fillStyle='#007b83';
    for(const p of pointsOnChart){
      if(dailyMetric()){
        const barWidth=Math.min(32,w/Math.max(1,(last-first)/DAY+1)*.7);
        const baseline = y(0);
        ctx.fillRect(p.x-barWidth/2,Math.min(p.y,baseline),barWidth,Math.max(2,Math.abs(baseline-p.y)));
      }else{
        ctx.beginPath();ctx.arc(p.x,p.y,points.length>60?2:4,0,Math.PI*2);ctx.fill();
      }
    }
    const labels=first===last?[rows[0]]:[rows[0],rows[Math.floor(rows.length/2)],rows[rows.length-1]].filter((p,i,a)=>a.findIndex(q=>q.date===p.date)===i);
    ctx.font='11px system-ui';ctx.fillStyle='#586970';ctx.textBaseline='top';
    labels.forEach((p,i)=>{ctx.textAlign=labels.length===1?'center':i===0?'left':i===labels.length-1?'right':'center';ctx.fillText(p.date,x(p.ts),top+h+12);});
    const now=points[points.length-1];
    status.textContent=points.length===1 && !dailyMetric()?
      tr('Erster Messpunkt: ','First observation: ')+fmt(now.value)+tr(' · Der Verlauf entsteht mit den nächsten täglichen Messungen.',' · Trend will develop over the next daily observations.')+note:
      tr('Letzter gemessener Wert: ','Latest measured value: ')+fmt(now.value)+' ('+now.date+') · '+points.length+(points.length===1?tr(' Messwert im Zeitraum.',' observation in the period.'):tr(' Messwerte im Zeitraum.',' observations in the period.'))+note;
    table(rows);
  }
  const heading = document.getElementById('insight-trend');
  const languageLink = document.querySelector('.navlinks .lang');
  const languagePath = languageLink.getAttribute('href');
  function selectOption(control, value, fallback) {
    control.value = value;
    if (control.selectedIndex < 0) control.value = fallback;
  }
  function restoreTrend() {
    const params = new URLSearchParams(location.search);
    selectOption(metric, params.get('metric'), 'stars');
    selectOption(period, params.get('period'), '30');
    refreshOptions();
    selectOption(project, params.get('repo'), project.options[0]?.value || '');
    languageLink.setAttribute('href', languagePath + location.search + location.hash);
    draw();
  }
  function saveTrend() {
    draw();
    const url = new URL(location.href);
    url.searchParams.set('repo', project.value);
    url.searchParams.set('metric', metric.value);
    url.searchParams.set('period', period.value);
    url.hash = heading.id;
    history.replaceState(null, '', url);
    languageLink.setAttribute('href', languagePath + url.search + url.hash);
  }
  ranking?.addEventListener('click', event => {
    const link = event.target.closest('.trend-link');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.pushState(null, '', link.href);
    restoreTrend();
    heading.focus({preventScroll:true});
    heading.scrollIntoView({block:'start'});
  });
  [project,metric,period].forEach(x=>x.addEventListener('change',saveTrend));
  window.addEventListener('popstate', restoreTrend);
  if('ResizeObserver' in window)new ResizeObserver(()=>draw()).observe(canvas.parentElement);
  else window.addEventListener('resize',draw);
  restoreTrend();
})();
