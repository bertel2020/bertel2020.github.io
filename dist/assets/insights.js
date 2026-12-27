(() => {
  'use strict';
  const el=document.getElementById('insights-data');
  if(!el)return;
  const data=JSON.parse(el.textContent), de=data.lang==='de', local=de?'de-DE':'en-GB';
  const tr=(a,b)=>de?a:b, fmt=n=>n==null?'—':Number(n).toLocaleString(local);
  const project=document.getElementById('insight-project'), metric=document.getElementById('insight-metric'), period=document.getElementById('insight-period');
  const canvas=document.getElementById('insight-canvas'), status=document.getElementById('insight-status'), raw=document.getElementById('insight-raw');
  const names=Object.keys(data.labels), repos=[...project.options].map(o=>({value:o.value,text:o.textContent}));
  const DAY=86400000;
  let previousMetric=null;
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
  function series(){
    const m=metric.value, repo=project.value, days=data.days;
    const youtube=m.startsWith('youtube_'), field=youtube?m.slice(8):m;
    const latest=days[days.length-1];
    if(!latest)return {rows:[],coverage:0,possible:youtube?data.youtube.length:names.length};
    // Freeze the comparison cohort to the current measured repositories. Missing
    // values in earlier days make the aggregate unavailable, not a false dip.
    const cohort=youtube?data.youtube.map(v=>v.id).filter(r=>latest.youtube?.[r]?.[field]!=null):
      names.filter(r=>latest.repos?.[r]?.[field]!=null);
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
    refreshOptions();
    const {rows,coverage,possible}=series(), points=rows.filter(r=>r.value!=null), width=canvas.clientWidth||300, height=265;
    const ratio=window.devicePixelRatio||1;canvas.width=Math.round(width*ratio);canvas.height=Math.round(height*ratio);
    const ctx=canvas.getContext('2d');if(!ctx)return;
    ctx.setTransform(ratio,0,0,ratio,0,0);ctx.clearRect(0,0,width,height);
    ctx.font='12px system-ui';ctx.fillStyle='#586970';
    const note=project.value==='all'&&coverage!==undefined?tr(' · Abdeckung: ',' · Coverage: ')+coverage+'/'+possible:'';
    if(points.length===0){
      ctx.textAlign='center';ctx.fillText(tr('Noch keine Messwerte für diese Auswahl','No observations for this selection'),width/2,height/2);
      status.textContent=tr('Fehlende Daten bleiben leer; es wird kein Nullwert angenommen.','Missing data stays blank; zero is not assumed.')+note;
      table(rows);return;
    }
    const l=width<420?55:70,r=18,top=21,bottom=37,w=Math.max(1,width-l-r),h=height-top-bottom;
    const maxVal=Math.max(...points.map(p=>p.value)), minVal=Math.min(...points.map(p=>p.value));
    const max=Math.max(4,Math.ceil(maxVal*1.12/4)*4),min=0;
    const y=v=>top+h-(v-min)/(max-min)*h;
    let first=rows[0].ts,last=rows[rows.length-1].ts;
    const x=ts=>first===last?l+w/2:l+(ts-first)/(last-first)*w;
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
      if(prev&&p.ts-prev.ts===DAY){ctx.beginPath();ctx.moveTo(x(prev.ts),y(prev.value));ctx.lineTo(x(p.ts),y(p.value));ctx.stroke();}
      prev=p;
    }
    ctx.fillStyle='#007b83';
    for(const p of points){ctx.beginPath();ctx.arc(x(p.ts),y(p.value),points.length>60?2:4,0,Math.PI*2);ctx.fill();}
    const labels=first===last?[rows[0]]:[rows[0],rows[Math.floor(rows.length/2)],rows[rows.length-1]].filter((p,i,a)=>a.findIndex(q=>q.date===p.date)===i);
    ctx.font='11px system-ui';ctx.fillStyle='#586970';ctx.textBaseline='top';
    labels.forEach((p,i)=>{ctx.textAlign=labels.length===1?'center':i===0?'left':i===labels.length-1?'right':'center';ctx.fillText(p.date,x(p.ts),top+h+12);});
    const now=points[points.length-1];
    status.textContent=points.length===1?
      tr('Erster Messpunkt: ','First observation: ')+fmt(now.value)+tr(' · Der Verlauf entsteht mit den nächsten täglichen Messungen.',' · Trend will develop over the next daily observations.')+note:
      tr('Letzter gemessener Wert: ','Latest measured value: ')+fmt(now.value)+' ('+now.date+') · '+points.length+tr(' Messwerte im Zeitraum.',' observations in the period.')+note;
    table(rows);
  }
  [project,metric,period].forEach(x=>x.addEventListener('change',draw));
  if('ResizeObserver' in window)new ResizeObserver(()=>draw()).observe(canvas.parentElement);
  else window.addEventListener('resize',draw);
  draw();
})();
