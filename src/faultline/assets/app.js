'use strict';
const $ = id => document.getElementById(id);
let currentCase, runs = {}, campaignCases = [], selectedJob = null, generation = 0;
let playing = false, lastFrame = 0, maxTime = 40, viewScenario, singleName = 'baseline';
const actionIds = ['nominal','run','reduce','compare','campaign','reset','import','apply','export'];
function status(text) { $('status').textContent = text; }
function error(text) { $('error').textContent = text; $('error').hidden = !text; }
function busy(value) { actionIds.forEach(id => $(id).disabled = value); $('cancel').hidden = !value; }
async function api(path, body) {
  const response = await fetch(path, body === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
}
function outcome(id, result) {
  const el = $(id); el.textContent = result ? result.outcome : 'Not run';
  el.className = result ? `outcome-${result.outcome}` : '';
}
function refreshCase(label) {
  $('case-label').textContent = label || `SEED ${currentCase.scenario.seed} · CUSTOM CASE`;
  const faults = currentCase.scenario.faults;
  $('metric-events').textContent = faults.length;
  $('events-detail').textContent = `${faults.reduce((s,f) => s+f.duration,0).toFixed(2)} s total event duration`;
  $('scenario-editor').value = JSON.stringify(currentCase.scenario,null,2);
  $('faults').replaceChildren();
  faults.forEach((f,i) => {
    const row = document.createElement('div'); row.className = 'fault-row'; row.dataset.index = i;
    const icon = document.createElement('span'); icon.className = 'fault-icon'; icon.textContent = String(i+1).padStart(2,'0');
    const description = document.createElement('div'); const title = document.createElement('b');
    title.textContent = `${f.kind[0].toUpperCase()+f.kind.slice(1)} / ${f.target}`;
    const detail = document.createElement('small');
    detail.textContent = `${f.onset.toFixed(2)}–${(f.onset+f.duration).toFixed(2)} s · ${f.duration.toFixed(2)} s window`;
    description.append(title,detail); const magnitude = document.createElement('span');
    magnitude.textContent = f.kind === 'dropout' ? 'HELD' : `${f.magnitude>0?'+':''}${f.magnitude.toFixed(2)} ${f.kind === 'delay'?'s':'m'}`;
    row.append(icon,description,magnitude); $('faults').append(row);
  });
  if (!faults.length) $('faults').textContent = 'No fault events. This is a nominal case.';
}
function showRuns(data, scenario) {
  playing = false; $('play').textContent = '▶'; runs = data; viewScenario = scenario;
  const paired = Boolean(data.baseline && data.robust); singleName = data.baseline ? 'baseline' : 'robust';
  $('robust-view').hidden = !paired; $('canvases').classList.toggle('paired', paired);
  $('left-label').textContent = singleName.toUpperCase();
  maxTime = Math.max(...Object.values(data).map(r => r.metrics.duration_s), 0.05);
  $('timeline').max = maxTime; $('timeline').value = maxTime;
  for (const name of ['baseline','robust']) {
    outcome(`metric-${name}`,data[name]);
    $(`${name}-detail`).textContent = data[name] ? `${data[name].metrics.duration_s.toFixed(2)} s · ${data[name].metrics.distance_m.toFixed(2)} m travelled` : 'Awaiting comparison';
  }
  $('left-outcome').textContent = data[singleName]?.outcome.toUpperCase() || 'READY';
  $('right-outcome').textContent = data.robust?.outcome.toUpperCase() || 'READY';
  render();
}
function resetView() {
  runs = {}; singleName = 'baseline'; $('play').textContent = '▶'; $('reduction-note').textContent = 'Bounded search · up to 60 evaluations / 15 s. Best verified simplification; not globally minimal.'; viewScenario = currentCase.scenario; maxTime = viewScenario.max_time;
  $('timeline').max = maxTime; $('timeline').value = 0; playing = false;
  $('robust-view').hidden = true; $('canvases').classList.remove('paired');
  $('left-label').textContent = 'BASELINE'; $('left-outcome').textContent = 'READY';
  ['baseline','robust'].forEach(n => {outcome(`metric-${n}`); $(`${n}-detail`).textContent = 'Not run for this case';});
  $('metric-attempts').textContent = '—'; $('attempts-detail').textContent = 'Every candidate is re-simulated';
  render();
}
async function launch(action, params = {}) {
  const mine = ++generation; error(''); busy(true); playing = false;
  status(`${action === 'reduce'?'Simplifying failure':action === 'campaign'?'Searching worlds':'Running '+action}…`);
  try {
    const started = await api('/api/jobs',{action,case:currentCase,params});
    if (mine !== generation) return;
    selectedJob = started.id;
    let job;
    do {
      await new Promise(resolve => setTimeout(resolve,120));
      job = await api(`/api/jobs/${started.id}`);
      if (mine !== generation) return;
      if (job.progress.attempts) {
        $('metric-attempts').textContent = job.progress.attempts;
        status(`Simplifying · ${job.progress.attempts}/${job.progress.budget} evaluations · ${job.progress.events} events retained`);
      } else if (job.progress.completed) status(`Campaign · ${job.progress.completed}/${job.progress.total} worlds tested`);
    } while (job.status === 'running');
    if (job.status !== 'done') throw new Error(job.error || 'Job stopped.');
    const result = job.result;
    if (action === 'reduce') {
      currentCase = result.case; refreshCase(`SEED ${currentCase.scenario.seed} · SIMPLIFIED CASE`); resetView();
      $('metric-attempts').textContent = result.evaluations;
      $('attempts-detail').textContent = result.budget_exhausted ? 'Budget reached · best verified result' : 'Search finished · best verified result';
      $('reduction-note').textContent = `${result.original_events} → ${result.reduced_events} events; ${result.original_duration_s.toFixed(2)} → ${result.reduced_duration_s.toFixed(2)} s. ${result.evaluations} real evaluations. Preserved: ${result.outcome}. ${result.claim}`;
      status(`Simplified: ${result.original_events} → ${result.reduced_events} events. Compare controllers to replay the result.`);
    } else if (action === 'campaign') {
      campaignCases = result.cases; $('results').replaceChildren();
      result.rows.forEach((row,i) => {
        const tr = document.createElement('tr');
        for (const value of [row.seed,row.nominal,row.outcome]) {const td=document.createElement('td');td.textContent=value;td.className=`outcome-${value}`;tr.append(td);}
        const td=document.createElement('td'), button=document.createElement('button');button.textContent='Load';
        button.addEventListener('click',()=>{if(selectedJob)return;currentCase=campaignCases[i];refreshCase(`SEED ${row.seed} · CAMPAIGN CASE`);resetView();status('Campaign case loaded. Run, simplify or compare it.');});td.append(button);tr.append(td);$('results').append(tr);
      });
      $('campaign-summary').textContent = `${result.failures}/${result.rows.length} ATTRIBUTABLE FAILURES`;
      status(`Campaign finished: ${result.failures}/${result.rows.length} failures with a successful no-fault reference.`);
    } else if (action === 'compare') {
      showRuns(result.results,result.scenario);
      status(`Same case: baseline ${result.results.baseline.outcome}; robust ${result.results.robust.outcome}.`);
    } else {
      if (action === 'run') {currentCase=result.case; refreshCase();}
      showRuns({[result.case.scenario.controller.name]:result.run},result.case.scenario);
      status(`${action === 'nominal'?'No-fault reference':'Fault case'}: ${result.run.outcome} at ${result.run.metrics.duration_s.toFixed(2)} s.`);
    }
  } catch (e) {if(mine===generation){error(e.message);status('Ready — review the message and try again.');}}
  finally {if(mine===generation){selectedJob=null;busy(false);}}
}
function frameAt(result,time) {
  if(!result)return null;
  let lo=0,hi=result.trace.length-1;
  while(lo<hi){const mid=Math.ceil((lo+hi)/2);if(result.trace[mid].t<=time)lo=mid;else hi=mid-1;}
  return result.trace[lo];
}
function draw(canvas,result,time) {
  if(!viewScenario)return;
  const dpr=window.devicePixelRatio||1, width=canvas.clientWidth, height=width/1.5;
  if(!width)return;
  canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
  const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
  const w=viewScenario.world,pad=16,scale=Math.min((width-2*pad)/w.width,(height-2*pad)/w.height);
  const ox=(width-w.width*scale)/2,oy=(height-w.height*scale)/2;
  const X=x=>ox+x*scale,Y=y=>height-oy-y*scale;
  ctx.strokeStyle='#263328';ctx.lineWidth=.65;
  for(let x=0;x<=w.width;x++){ctx.beginPath();ctx.moveTo(X(x),Y(0));ctx.lineTo(X(x),Y(w.height));ctx.stroke();}
  for(let y=0;y<=w.height;y++){ctx.beginPath();ctx.moveTo(X(0),Y(y));ctx.lineTo(X(w.width),Y(y));ctx.stroke();}
  ctx.strokeStyle='#53604d';ctx.lineWidth=1.2;ctx.strokeRect(X(0),Y(w.height),w.width*scale,w.height*scale);
  for(const [i,o] of w.obstacles.entries()){
    ctx.fillStyle='#303b2e';ctx.strokeStyle='#61705a';ctx.fillRect(X(o.x),Y(o.y+o.height),o.width*scale,o.height*scale);ctx.strokeRect(X(o.x),Y(o.y+o.height),o.width*scale,o.height*scale);
    if(width>380){ctx.fillStyle='#a0ad94';ctx.font='8px monospace';ctx.fillText(i?'RACK '+i:'PALLET',X(o.x)+5,Y(o.y+o.height)+13);}
  }
  ctx.strokeStyle='#c4ee89';ctx.beginPath();ctx.arc(X(w.goal[0]),Y(w.goal[1]),.27*scale,0,Math.PI*2);ctx.stroke();
  ctx.beginPath();ctx.moveTo(X(w.goal[0])-.4*scale,Y(w.goal[1]));ctx.lineTo(X(w.goal[0])+.4*scale,Y(w.goal[1]));ctx.moveTo(X(w.goal[0]),Y(w.goal[1])-.4*scale);ctx.lineTo(X(w.goal[0]),Y(w.goal[1])+.4*scale);ctx.stroke();
  const row=frameAt(result,time), pose=row||{x:w.start[0],y:w.start[1],heading:w.start[2]};
  if(result){ctx.strokeStyle='#c4ee8977';ctx.lineWidth=1.8;ctx.beginPath();for(const r of result.trace){if(r.t>time)break;ctx.lineTo(X(r.x),Y(r.y));}ctx.stroke();}
  if(row?.scan){
    // Analysis renderer has truth trace access; controller does not. Locate sampled pose.
    const measured=frameAt(result,row.scan.measured_at);ctx.strokeStyle=row.t-row.scan.measured_at>.25?'#e7b86b66':'#c4ee892c';ctx.lineWidth=.6;
    row.scan.values.forEach((r,i)=>{const a=measured.heading+(i-18)*Math.PI/18;ctx.beginPath();ctx.moveTo(X(measured.x),Y(measured.y));ctx.lineTo(X(measured.x+r*Math.cos(a)),Y(measured.y+r*Math.sin(a)));ctx.stroke();});
  }
  const ended=result&&time>=result.metrics.duration_s;
  ctx.save();ctx.translate(X(pose.x),Y(pose.y));ctx.rotate(-pose.heading);
  ctx.fillStyle=ended&&result.outcome==='collision'?'#ef9985':'#c4ee89';ctx.strokeStyle='#eef8dc';ctx.lineWidth=1.5;
  ctx.beginPath();ctx.arc(0,0,viewScenario.robot.radius*scale,0,Math.PI*2);ctx.fill();ctx.stroke();
  ctx.fillStyle='#192117';ctx.beginPath();ctx.moveTo(.22*scale,0);ctx.lineTo(-.08*scale,-.11*scale);ctx.lineTo(-.08*scale,.11*scale);ctx.closePath();ctx.fill();ctx.restore();
  ctx.fillStyle='#8f9c87';ctx.font='8px monospace';ctx.fillText('0 m',X(0)+4,Y(0)-4);ctx.fillText(`${w.width} m`,X(w.width)-28,Y(0)-4);
}
function render() {
  const time=Number($('timeline').value);
  $('time').textContent=`${time.toFixed(2)} / ${maxTime.toFixed(2)} s`;
  draw($('world-baseline'),runs[singleName],time);if(!$('robust-view').hidden)draw($('world-robust'),runs.robust,time);
  const row=frameAt(runs[singleName],time);
  $('observation').textContent=row ? `${singleName} at ${row.t.toFixed(2)} s · Scan age: ${row.scan?(row.t-row.scan.measured_at).toFixed(2)+' s':'no reading'} · speed ${row.speed.toFixed(2)} m/s · ${row.active_faults.length} active events`:'Run a case to inspect sensor freshness.';
  document.querySelectorAll('.fault-row').forEach(el=>{const f=currentCase.scenario.faults[Number(el.dataset.index)];el.classList.toggle('active',Boolean(viewScenario.faults.length&&f&&time>=f.onset&&time<f.onset+f.duration));});
}
function animate(timestamp) {if(playing){const time=Math.min(maxTime,Number($('timeline').value)+(timestamp-lastFrame)/1000*Number($('speed').value));$('timeline').value=time;render();if(time>=maxTime){playing=false;$('play').textContent='▶';}}lastFrame=timestamp;requestAnimationFrame(animate);}
for(const action of ['nominal','run','reduce','compare'])$(action).addEventListener('click',()=>launch(action));
$('campaign-form').addEventListener('submit',e=>{e.preventDefault();launch('campaign',{seed:Number($('seed').value),count:Number($('count').value),kind:$('kind').value,target:$('target').value});});
$('cancel').addEventListener('click',async()=>{if(selectedJob){try{await api(`/api/jobs/${selectedJob}/cancel`,{});status('Cancellation requested…');}catch(e){error(e.message);}}});
$('timeline').addEventListener('input',()=>{playing=false;$('play').textContent='▶';render();});
$('play').addEventListener('click',()=>{if(!Object.keys(runs).length)return;if(Number($('timeline').value)>=maxTime)$('timeline').value=0;playing=!playing;$('play').textContent=playing?'Ⅱ':'▶';});
$('help-toggle').addEventListener('click',()=>{$('help').hidden=!$('help').hidden;});
$('export').addEventListener('click',()=>{if(!currentCase)return;const blob=new Blob([JSON.stringify(currentCase,null,2)+'\n'],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=`faultline-seed-${currentCase.scenario.seed}.case.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('import').addEventListener('click',()=>$('file').click());
async function applyCase(data,label){
  // API validation happens before any worker executes; nominal gives a useful reference.
  const previous=currentCase;busy(true);currentCase=data;
  try {if(!data?.scenario?.faults)throw new Error('Choose a complete Faultline case JSON.');
    const response=await api('/api/jobs',{action:'nominal',case:data});
    selectedJob=response.id;busy(true);error('');
    let job;do{await new Promise(resolve=>setTimeout(resolve,120));job=await api(`/api/jobs/${response.id}`);}while(job.status==='running');
    if(job.status!=='done')throw new Error(job.error);
    refreshCase(label);resetView();showRuns({[data.scenario.controller.name]:job.result.run},job.result.case.scenario);status(`Case validated. No-fault reference: ${job.result.run.outcome}.`);
  }catch(e){currentCase=previous;error(e.message);}finally{selectedJob=null;busy(false);}
}
$('file').addEventListener('change',async()=>{const file=$('file').files[0];try{if(file){if(file.size>128000)throw new Error('Case exceeds the 128 kB limit.');await applyCase(JSON.parse(await file.text()),'IMPORTED CASE');}}catch(e){error(e.message);}$('file').value='';});
$('apply').addEventListener('click',async()=>{try{await applyCase({schema_version:1,scenario:JSON.parse($('scenario-editor').value),expected_outcome:null,expected_digest:null},'EDITED CASE');}catch(e){error(e.message);}});
async function reset(){try{error('');currentCase=await api('/api/demo');refreshCase('SEED 7 · KNOWN DEMO');resetView();status('Known demo ready. Start with the nominal route.');}catch(e){error(`Cannot reach local service: ${e.message}`);}}
$('reset').addEventListener('click',reset);window.addEventListener('resize',render);reset();requestAnimationFrame(animate);
