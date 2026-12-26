import {joinReports, exportRows, bridgeNote, rest} from './data.mjs'

const $ = id => document.getElementById(id)
const raw = 'https://raw.githubusercontent.com/michaelmhzou/windsor-truck-crossings-2026/main/'
const count = n => n == null ? '—' : Math.round(n).toLocaleString('en-US')
const pct = n => n == null ? '—' : n.toFixed(2) + '%'
const signed = (n, format = pct) => (n > 0 ? '+' : '') + format(n)
const tone = n => n > 0 ? 'pos' : n < 0 ? 'neg' : ''
const date = (m, month = 'short') => new Date(m.month+'-01T12:00:00Z')
  .toLocaleDateString('en-US', {month, year:'numeric', timeZone:'UTC'})
const peerName = () => $('peer').selectedOptions[0].textContent
let data, end, windowSize = 12, growth = true, download
$('about').onclick = () => $('method').showModal()

async function load(prefix) {
  const signal = AbortSignal.timeout(9000)
  const parts = await Promise.all(['monthly.csv','benchmark.csv'].map(async file => {
    const r = await fetch(prefix + file, {cache:'no-cache',signal})
    if (!r.ok) throw Error('Unable to load '+file)
    return r.text()
  }))
  return joinReports(...parts)
}

function sparkline(values) {
  if (values.length < 2 || values.some(v => v == null)) return ''
  const low = Math.min(...values), span = Math.max(...values) - low
  const pts = values.map((v,i) => [2 + i*76/(values.length-1), 31 - 26*(v-low)/(span || 1)])
  const [x,y] = pts.at(-1)
  return `<svg class="spark" viewBox="0 0 82 35" aria-hidden="true">
    <polygon points="2,35 ${pts.join(' ')} 78,35" fill="#e4f5f1"/>
    <polyline points="${pts.join(' ')}" stroke="#00877a" stroke-width="2" fill="none" stroke-linejoin="round"/>
    <circle cx="${x}" cy="${y}" r="3" fill="#00877a"/></svg>`
}

function render() {
  const m = data[end], w = m.lookup.Windsor, other = m.lookup[rest], province = m.lookup.Ontario
  $('period').value = m.month
  $('prev').disabled = end === 0
  $('next').disabled = end === data.length-1
  $('flag').hidden = !Object.values(m.lookup).some(r=>r.preliminary)
  const history = data.slice(Math.max(0,end-11),end+1)
  const indicator = (title, value, key, change, comparison, format) =>
    `<article class="metric"><h2>${title}</h2><strong>${value}</strong>
    ${sparkline(history.map(key))}
    <p><b class="${tone(change)}">${signed(change,format)}</b> ${comparison}</p></article>`
  $('kpis').innerHTML = [
    indicator('Truck entries', count(w.entries), r=>r.windsor_total_entries, w.mom_change_pct, 'vs last month'),
    indicator('Daily average', count(w.avg_daily_entries), r=>r.avg_daily_entries, m.daily_mom_change_pct, 'vs last month'),
    indicator('Year-over-year growth',signed(w.yoy_change_pct), r=>r.total_yoy_change_pct, w.yoy_change_entries,'entries',count),
    indicator('Share of Ontario',pct(w.ontario_share_pct), r=>r.lookup.Windsor.ontario_share_pct, w.ontario_share_yoy_pp,'vs last year',n=>n==null?'—':n.toFixed(2)+' pp')
  ].join('')
  $('share').textContent = m.month < '2026-07' ? 'Pre-opening' : pct(m.gordie_howe_share_pct)
  $('bridgeChange').textContent = bridgeNote(m)
  $('split').innerHTML = `<div><i></i>Gordie Howe Bridge<b>${count(m.gordie_howe_entries)}</b></div>
    <div><i></i>Other Windsor ports<b>${count(m.other_port_entries)}</b></div>`
  const delta = r => r.yoy_change_entries === 0 ? 'the same number of' :
    count(Math.abs(r.yoy_change_entries)) + (r.yoy_change_entries>0 ? ' more' : ' fewer')
  $('insight').innerHTML = `<strong>${date(m,'long')}</strong><span>${
    [w,other,province].every(r=>r.yoy_change_entries!=null) ?
    `Compared with a year earlier, Windsor recorded <b>${delta(w)}</b> truck entries and the rest of Ontario recorded <b>${delta(other)}</b>. Ontario’s total changed by <b>${signed(province.yoy_change_pct)}</b>.` :
    'A complete prior-year comparison is unavailable.'}</span>`
  $('rankNote').textContent = date(m,'long') + ' · Four selected locations ranked by entries. Shares include all Ontario ports in the denominator.'
  $('rows').innerHTML = m.ranked.map(r => `<tr class="${r===w?'windsor':''}">
    <td>${r.rank_among_four}</td><td>${r.location}</td><td>${count(r.entries)}</td>
    <td>${count(r.prior_year_entries)}</td><td class="${tone(r.yoy_change_entries)}">${signed(r.yoy_change_entries,count)}</td>
    <td class="${tone(r.yoy_change_pct)}">${signed(r.yoy_change_pct)}</td>
    <td><span><i style="width:${r.ontario_share_pct}%"></i></span>${pct(r.ontario_share_pct)}</td></tr>`).join('')
  if (download) URL.revokeObjectURL(download)
  download = URL.createObjectURL(new Blob([exportRows(m)],{type:'text/csv;charset=utf-8'}))
  $('csv').href = download
  $('csv').download = 'ontario-crossings-'+m.month+'.csv'
  draw()
}

function draw() {
  const months = data.slice(Math.max(0,end-windowSize+1),end+1)
  const format = v=>growth ? signed(v) : count(v)
  const field = growth ? 'yoy_change_pct' : 'entries'
  const series = ['Windsor',$('peer').value].map(place=>months.map(m=>m.lookup[place][field]))
  const names = ['Windsor',peerName()]
  const colors = ['#007e76','#c4532e']
  const values = series.flat().filter(v=>v!=null)
  const min = Math.min(...values,0), max = Math.max(...values,0)
  const rough = (max-min || 1)/4
  const power = 10**Math.floor(Math.log10(rough))
  const step = [1,2,2.5,5,10].find(s=>s*power>=rough)*power
  const bottom = Math.floor(min/step), top = Math.ceil(max/step) || (bottom===0?1:0)
  const plot = $('plot'), graph = $('graph'), tip = $('tip')
  const width = plot.clientWidth, height = plot.clientHeight
  if (!width) return
  const left = 46, right = width-17, last = months.length-1
  const x = i=>last ? left+i*(right-left)/last : (left+right)/2
  const y = n=>12+(height-47)*(top-n/step)/(top-bottom)
  let html = ''
  for (let t=bottom; t<=top; t++) {
    const value = t*step, pos = y(value)
    const tick = growth ? value+'%' : value>=1000 ? value/1000+'k' : value
    html += `<line x1="${left-7}" x2="${right+6}" y1="${pos}" y2="${pos}" stroke="${t?'#e2eaee':'#a6bbc6'}"/>
      <text x="${left-13}" y="${pos+4}" text-anchor="end">${tick}</text>`
  }
  const stride = Math.ceil(months.length / Math.max(2,Math.floor((right-left)/43)))
  months.forEach((m,i)=>{
    if (i===last || (i%stride===0 && last-i>=stride*.65))
      html += `<text x="${x(i)}" y="${height-9}" text-anchor="middle">${date(m).slice(0,3)}</text>`
  })
  series.forEach((values,s)=>{
    let d = ''
    values.forEach((v,i)=>{
      if (v!=null) d += (values[i-1]==null?'M':'L')+x(i)+' '+y(v)+' '
    })
    html += `<path d="${d}" fill="none" stroke="${colors[s]}" stroke-width="3" stroke-dasharray="${s?'7 5':'none'}" stroke-linecap="round" stroke-linejoin="round"/>`
    values.forEach((v,i)=>{
      if (v!=null && (last<14 || i===last || values[i-1]==null))
        html += `<circle cx="${x(i)}" cy="${y(v)}" r="${i===last?5:3.5}" fill="${colors[s]}" stroke="white" stroke-width="1.5"/>`
    })
  })
  months.forEach((m,i)=>{
    const start = i ? (x(i-1)+x(i))/2 : left-6
    const stop = i===last ? right+6 : (x(i)+x(i+1))/2
    const desc = names.map((n,s)=>n+' '+format(series[s][i])).join(', ')
    html += `<g class="point" tabindex="0" role="img" aria-label="${date(m)}. ${desc}">
      <line class="guide" x1="${x(i)}" x2="${x(i)}" y1="3" y2="${height-26}" stroke="#7695a3" stroke-dasharray="3 3"/>
      <rect x="${start}" width="${stop-start}" height="${height}" fill="transparent"/></g>`
  })
  tip.hidden = true
  graph.setAttribute('aria-label',names.join(' and ') + (growth?' annual growth':' monthly entries'))
  graph.setAttribute('role','group')
  graph.innerHTML = html
  graph.querySelectorAll('.point').forEach((el,i)=>{
    function show() {
      tip.innerHTML = '<b>'+date(months[i],'long')+'</b>'+names.map((n,s)=>
        '<div>'+n+'<b>'+format(series[s][i])+'</b></div>').join('')
      tip.hidden = false
      tip.style.left = Math.max(0,Math.min(x(i)+12+tip.offsetWidth>width?x(i)-tip.offsetWidth-12:x(i)+12,width-tip.offsetWidth))+'px'
      tip.style.top = '8px'
    }
    el.onpointerenter = el.onfocus = el.onclick = show
    el.onblur = el.onpointerleave = () => tip.hidden = true
    el.onkeydown = e=>{
      if (e.key==='Escape') tip.hidden=true
      if (e.key==='ArrowRight') el.nextElementSibling?.focus()
      if (e.key==='ArrowLeft' && i) el.previousElementSibling.focus()
    }
  })
  $('dates').textContent = date(months[0]) + (last?' – '+date(months[last]):'')
  $('growth').setAttribute('aria-pressed',growth)
  $('volume').setAttribute('aria-pressed',!growth)
  document.querySelectorAll('[data-n]').forEach(btn=>btn.setAttribute('aria-pressed',Number(btn.dataset.n)===windowSize))
}

async function start() {
  try {
    data = await load(raw)
    $('status').hidden = true
  } catch {
    data = await load('./')
    $('status').textContent = 'GitHub data unavailable. Showing the saved release through '+date(data.at(-1),'long')+'. Reload to retry.'
  }
  end = data.length-1
  for(const m of [...data].reverse()) $('period').add(new Option(date(m,'long'),m.month))
  $('prev').onclick = ()=>{if(end>0){end--;render()}}
  $('next').onclick = ()=>{if(end<data.length-1){end++;render()}}
  $('period').onchange = ()=>{end=data.findIndex(m=>m.month===$('period').value);render()}
  $('peer').onchange = draw
  $('growth').onclick = ()=>{growth=true;draw()}
  $('volume').onclick = ()=>{growth=false;draw()}
  document.querySelectorAll('[data-n]').forEach(btn=>btn.onclick=()=>{windowSize=Number(btn.dataset.n);draw()})
  $('report').hidden = false
  render()
  new ResizeObserver(draw).observe($('plot'))
}
start().catch(error=>{
  console.error(error)
  $('report').hidden = true
  $('status').hidden = false
  $('status').innerHTML = 'Could not verify the data. <a href="https://github.com/michaelmhzou/windsor-truck-crossings-2026#readme">Read the report on GitHub</a>.'
})
