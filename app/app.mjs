import { intro, audioSrc, levels } from './narration.mjs'
import { voice } from './voice.mjs'
import { orbit } from './sky.mjs'
import { projects, records, byId, tasks, prompts, activity, forecastScore } from './workspace.mjs'

const $ = (s) => document.querySelector(s)
const view = $('#view'),
  modal = $('dialog')
const key = 'atlas:' + document.documentElement.dataset.run
const duration = Math.round(intro + levels.length / 30)
const tourTitle = `▶ Play walkthrough · ${Math.floor(duration / 60)}:${String(duration % 60).padStart(2, '0')}`
const standalone = document.documentElement.hasAttribute('data-tour')
const state = (!standalone && JSON.parse(sessionStorage.getItem(key) || 'null')) || {
  mode: 'codex',
  done: [],
  question: null,
  project: 'all',
}
function save() {
  if (!standalone) sessionStorage.setItem(key, JSON.stringify(state))
}
let map
let revealLibrary = false
const paths = {
  home: 'M3 10 12 3l9 7v11h-7v-7h-4v7H3z',
  workspace: 'M3 4h7v7H3zM14 4h7v7h-7zM3 15h7v6H3zM14 15h7v6h-7z',
  chat: 'M21 11a9 8 0 0 1-9 8H8l-5 3 1.6-6A9 8 0 1 1 21 11ZM8 10h8m-8 4h5',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  note: 'M5 3h10l4 4v14H5zM14 3v6h5M9 13h6m-6 4h4',
  skill: 'M12 2c1 7 3 9 10 10-7 1-9 3-10 10-1-7-3-9-10-10 7-1 9-3 10-10Z',
  trend: 'M3 18l6-7 4 3 8-10m-6 0h6v6',
  vision: 'M2 12Q12 -3 22 12 12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  layers: 'M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
  pulse: 'M2 12h5l3-9 4 18 3-9h5',
  codex: 'M12 1l2.4 8.6L23 12l-8.6 2.4L12 23l-2.4-8.6L1 12l8.6-2.4Z',
  claude: 'M12 2v20M2 12h20M5 5l14 14m0-14L5 19M8 3l8 18M3 16l18-8M3 8l18 8M8 21l8-18',
  reset: 'M4 10a8 8 0 1 1 1 7M4 4v6h6',
  check: 'M4 12l5 5L20 6',
  info: 'M12 11v6M12 7v.5M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
}
function icon(name) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" class="i ${name}"><path d="${paths[name]}"/></svg>`
}
const names = ['trend', 'vision', 'layers', 'pulse']
for (const a of document.querySelectorAll('nav a'))
  a.insertAdjacentHTML('afterbegin', icon(a.hash.slice(1)))
$('#about').insertAdjacentHTML('beforeend', icon('info'))
const skills = records.filter((r) => r.kind === 'skill')
const notes = records.filter((r) => r.kind === 'note')
const modes = { codex: 'ChatGPT · Astra', claude: 'Claude · Opus' }
function switcher() {
  return `<div class="modes" role="group" aria-label="Assistant view">${Object.entries(modes)
    .map(
      ([m, name]) =>
        `<button data-mode="${m}" aria-pressed="${state.mode === m}">${icon(m)}${name}</button>`,
    )
    .join('')}</div>`
}
function task(t) {
  const done = state.done.includes(t.source)
  return `<div class="task"><button class="tick" data-task="${t.source}" aria-pressed="${done}" aria-label="Complete: ${t.title}">${done ? icon('check') : ''}</button>
 <button class="taskOpen" data-note="${t.source}">${t.title}<small>${done ? 'Completed' : t.due} · ${projects[byId.get(t.source).project].name}</small></button></div>`
}
function chart({ label, days }, index) {
  return `<div class="chart series${index}"><div><span>${label}</span><b>${days.reduce((a, b) => a + b)}</b></div>
 <div class="heat" aria-label="12 weeks of synthetic activity">${days.map((n, i) => `<i data-n="${n}" title="Week ${1 + Math.floor(i / 7)}, ${['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][i % 7]} · ${n} ${label.toLowerCase()}"></i>`).join('')}</div></div>`
}
function projectButton(p, i) {
  return `<button class="project p${i}" data-project="${i}"><span class="tile">${icon(names[i])}</span><span>${p.name}<small>${p.area}</small></span>${icon('arrow')}</button>`
}
function noteLink(r) {
  return `<button class="noteLink" data-note="${r.id}">${icon(r.kind)}<span>${r.name}</span>${icon('arrow')}</button>`
}
function home() {
  view.innerHTML = `<div class="dashboard">
 <aside class="left"><section><div class="line"><h2>Priorities</h2><small>${state.done.length} / ${tasks.length} done</small></div>${tasks.map(task).join('')}</section>
 <section class="activity"><div class="line"><h2>Activity</h2><small>12 weeks</small></div>${activity.map(chart).join('')}<small class="caption">Synthetic activity</small></section></aside>
 <section class="center">
 ${switcher()}
 <button class="homeTalk" id="talk">
  <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M2 10v4m4-8v12m4-16v20m4-17v14m4-11v8m4-6v4"/></svg>
  <span>Talk with ${state.mode === 'codex' ? 'Astra' : 'Opus'}</span>
  <small>Bike demand · Voice demo</small>${icon('arrow')}
 </button>
 <div class="map" id="graph"><canvas></canvas></div>
 <div class="mapbar">
 <button data-filter="note"><i></i>${notes.length} notes</button><button data-filter="skill"><i></i>${skills.length} skills</button>
 <span class="divider"></span><button id="minus" aria-label="Zoom out">−</button><button id="plus" aria-label="Zoom in">+</button>
 <button id="reset" title="Reset map" aria-label="Reset map">${icon('reset')}</button><button id="motion"></button></div>
 <small class="hint"><span class="desktop">Drag to rotate · Scroll to zoom · Select a point to explore</span><span class="touch">Drag to rotate · Pinch to zoom · Tap a point</span></small>
 </section>
 <aside class="right"><section><div class="line"><h2>Projects &amp; Study</h2></div>${projects.map(projectButton).join('')}</section>
 <section class="skills"><div class="line"><h2>Skills</h2><button data-filter="skill">View all ${skills.length} ${icon('arrow')}</button></div>${skills.slice(0, 5).map(noteLink).join('')}</section></aside>
 </div>
 <div class="tourBar">
  <button class="experiment" id="forecast">${icon('trend')}Test the forecast</button>
  <button class="watch" id="tour">${tourTitle}</button>
 </div>`
  $('#talk').onclick = () => openVoice()
  $('#tour').onclick = playTour
  $('#forecast').onclick = tryForecast
  const box = $('#graph')
  if (matchMedia('(max-width: 720px)').matches) box.classList.add('radar')
  map = orbit({
    box,
    canvas: $('canvas'),
    motion: $('#motion'),
    items: records,
    mode: state.mode,
    select: showNote,
    detail: modal,
  })
  $('canvas').setAttribute(
    'aria-label',
    'Use arrow keys to rotate, plus and minus to zoom. Browse the same records in Workspace.',
  )
  $('#plus').onclick = () => map.zoom(1.25)
  $('#minus').onclick = () => map.zoom(0.8)
  $('#reset').onclick = () => map.reset()
}
function workspace() {
  const group = state.project
  const i = Number(group)
  const project = projects[i]
  const list = records.filter((r) => group === 'all' || group === r.kind || i === r.project)
  const heading = project?.name || { all: 'All records', note: 'Study notes', skill: 'Skills' }[group]
  view.innerHTML = `<div class="inner"><div class="line"><h1>Workspace</h1><a href="#chat">Guided chat ${icon('arrow')}</a></div>
 <div class="work"><aside><section><h2>Projects &amp; Study</h2>${projects.map(projectButton).join('')}</section>
 <section><h2>Priorities</h2>${tasks.map(task).join('')}</section></aside>
 <section class="library"><div class="filters">${['all', 'note', 'skill'].map((f, j) => `<button aria-pressed="${group === f}" data-filter="${f}">${['All', 'Notes', 'Skills'][j]}</button>`).join('')}</div>
 <h2>${heading} <small>${list.length}</small></h2>
 ${project ? `<p>${project.goal}</p>` : ''}
 <div class="shelf">${list.map((r) => `<button data-note="${r.id}" class="entry"><small>${icon(r.kind)}${r.kind} · ${projects[r.project].name}</small><strong>${r.name}</strong><span>${r.text}</span></button>`).join('')}</div>
 </section></div></div>`
}
function chat() {
  const history = []
  let q = prompts[state.question]
  for (let i = 0; i < state.depth && q?.followUp; i++) {
    history.push(q)
    q = q.followUp
  }
  view.innerHTML = `<div class="inner"><div class="line"><h1>Guided chat</h1>${switcher()}</div>
 <div class="conversation"><section class="questions"><a class="vLink" href="#voice">◖ &nbsp; Voice demo · Bike demand</a><h2>Choose a conversation</h2>${prompts.map((p, i) => `<button data-question="${i}" aria-pressed="${state.question === i}">${p.question}${icon('arrow')}</button>`).join('')}<a class="watch" href="#home">‹ Back to Home</a></section>
 <section class="thread" aria-live="polite">
 ${history.length ? `<button class="earlier" data-previous>‹ Previous turn · ${history.at(-1).answer}</button>` : ''}
 ${q ? `<div class="bubble">${q.question}</div>` : ''}
 <div class="speaker">${icon(state.mode)}${modes[state.mode]} <small>Guided demo</small></div>
 ${q ? `<small class="label">Sample response</small><p>${q.answer}</p>${q.next ? `<p>${q.next}</p>` : ''}<div class="sources"><h2>Sources</h2>${q.refs.map((id) => noteLink(byId.get(id))).join('')}</div>` : `<h2>Explore the sample workspace</h2><p>Choose a prompt to trace a project decision back to its study notes. Open a source to see how it connects to the rest of the map.</p>`}
 ${q?.followUp ? `<button class="follow" data-next><span><small>Continue the conversation</small>${q.followUp.question}</span>${icon('arrow')}</button>` : ''}
 <small class="caption">Prewritten replies from synthetic notes. No live model calls.</small></section></div></div>`
}
function dialog(title, eyebrow, body) {
  $('#preview').innerHTML =
    `<small class="label">${eyebrow}</small><h2 id="modalTitle">${title}</h2>${body}`
  if (!modal.open) modal.showModal()
  modal.scrollTop = 0
  $('.close').focus()
}
function tryForecast() {
  stopTour()
  dialog('When should we switch models?', 'Bike demand · Synthetic experiment', `
    <div class="experimentBody">
      <p>The vans leave at 7 am. Use the neural net when the forecast predicts rain and Lasso otherwise. How many wrong calls can we afford?</p>
      <label for="missed">Missed showers <span><b id="wetCount"></b> / 24 rainy hours</span></label>
      <input id="missed" type="range" min="0" max="24" value="6">
      <label for="alarms">False alarms <span><b id="dryCount"></b> / 144 dry hours</span></label>
      <input id="alarms" type="range" min="0" max="144" value="12">
      <div class="estimate" aria-live="polite" aria-atomic="true">
        <small>Estimated error in bikes per hour · Lower is better</small>
        <div><span>Always Lasso</span><strong id="baseline"></strong></div>
        <div><span>Switch on forecast</span><strong id="switched"></strong></div>
        <p id="decision"></p>
      </div>
      <small>Each hour uses the average error for its weather. This is a simulation using the sample week.</small>
      <div class="experimentLinks">
        <button data-note="switchtest">${icon('note')}Open test note</button>
        <button id="retry">${icon('reset')}Reset</button>
      </div>
    </div>`)
  const missed = $('#missed'), alarms = $('#alarms')
  function update() {
    const { baseline, switched, difference } = forecastScore(missed.valueAsNumber, alarms.valueAsNumber)
    $('#wetCount').textContent = missed.value
    $('#dryCount').textContent = alarms.value
    // Show enough precision to see the crossover between the two rules.
    const digits = difference !== 0 && Math.abs(difference) < 0.84 ? 4 : 2
    $('#baseline').textContent = baseline.toFixed(digits)
    $('#switched').textContent = switched.toFixed(digits)
    $('#decision').textContent = difference === 0 ? 'Both rules perform equally well.' :
      (difference < 0 ? 'Switching' : 'Lasso') + ' cuts the week’s total absolute error by ' +
      Number(Math.abs(difference).toFixed(2)) + ' bikes.'
  }
  missed.oninput = alarms.oninput = update
  $('#retry').onclick = () => {
    missed.value = missed.defaultValue
    alarms.value = alarms.defaultValue
    update()
    missed.focus()
  }
  update()
}
function showNote(r) {
  const t = tasks.find((t) => t.source === r.id)
  dialog(
    r.name,
    `Synthetic ${r.kind} · ${projects[r.project].name}`,
    `<p>${r.text}</p>${t ? task(t) : ''}<div class="sources"><h3>Linked notes</h3>${r.links.map((id) => noteLink(byId.get(id))).join('')}</div><button class="jump" data-project="${r.project}">Open project ${icon('arrow')}</button>`,
  )
}
$('#about').onclick = () =>
  dialog(
    'About this demo',
    'Atlas · Local session',
    `<p>All notes, skills, tasks, commits and activity are synthetic. The two maps use the same sample records. Only the bright teal dots and violet diamonds open records.</p><p>Guided chat uses prewritten answers. No models, accounts or personal files are connected. Changes to priorities last in this tab until the demo restarts.</p><button class="jump" id="restart">Reset sample workspace ${icon('reset')}</button>`,
  )
// Start playback in the original click so browsers keep the user gesture.
function openVoice(audio) {
  stopTour()
  history.pushState(null, '', '#voice')
  render(audio || new Audio(audioSrc))
  positionView()
  $('.vPlay').focus({ preventScroll: true })
}
let stopTour = () => {}
function playTour() {
  const track = new Audio(audioSrc)
  let frame
  function stop() {
    track.pause()
    cancelAnimationFrame(frame)
    window.removeEventListener('pagehide', stop)
    stopTour = () => {}
    if ($('#tour')) {
      $('#tour').textContent = tourTitle
      $('#tour').onclick = playTour
    }
  }
  let shown
  function show(mode) {
    if (shown === mode) return
    shown = mode
    if (state.mode !== mode) {
      state.mode = mode
      map?.()
      home()
      document.body.dataset.mode = mode
    }
    $('#tour').textContent = '■ Stop walkthrough'
    $('#tour').onclick = () => { stop(); render() }
  }
  function advance() {
    if (modal.open || document.body.dataset.page !== 'home') return stop()
    if (track.currentTime >= intro - .05) {
      window.removeEventListener('pagehide', stop)
      stopTour = () => {}
      openVoice(track)
      return
    }
    show(track.currentTime < intro / 2 ? 'codex' : 'claude')
    frame = requestAnimationFrame(advance)
  }
  stopTour = stop
  window.addEventListener('pagehide', stop)
  track.play().catch(() => {
    stop()
    if ($('#tour')) $('#tour').textContent = 'Playback unavailable · Try again'
  })
  advance()
}
function render(audio) {
  stopTour()
  map?.()
  map = null
  const route = location.hash.slice(1)
  const page = ['workspace', 'chat', 'voice'].includes(route) ? route : 'home'
  document.body.dataset.page = page
  document.body.dataset.mode = state.mode
  for (const a of document.querySelectorAll('nav a'))
    a.setAttribute('aria-current', a.hash === '#' + (page === 'voice' ? 'chat' : page) ? 'page' : 'false')
  if (page === 'voice') map = voice(view, modes[state.mode], audio)
  else ({ home, workspace, chat })[page]()
  if (route === 'forecast') {
    history.replaceState(null, '', '#home')
    $('#forecast').focus({ preventScroll: true })
    tryForecast()
  }
}
document.addEventListener('click', (e) => {
  const button = e.target.closest('button')
  if (!button) return
  const d = button.dataset
  if (d.note) return showNote(byId.get(d.note))
  if (d.task) {
    const done = new Set(state.done)
    if (done.has(d.task)) done.delete(d.task)
    else done.add(d.task)
    state.done = [...done]
    save()
    for (const row of view.querySelectorAll('.task'))
      if (row.querySelector('[data-task]').dataset.task === d.task)
        row.outerHTML = task(tasks.find((t) => t.source === d.task))
    const count = $('.left .line small')
    if (count) count.textContent = state.done.length + ' / ' + tasks.length + ' done'
    if (modal.open) showNote(byId.get(d.task))
    else view.querySelector(`[data-task="${d.task}"]`).focus({ preventScroll: true })
    return
  }
  if (d.project || d.filter) {
    state.project = d.project || d.filter
    save()
    modal.close()
    revealLibrary = matchMedia('(max-width:720px)').matches
    if (location.hash !== '#workspace') location.hash = 'workspace'
    else {
      render()
      positionView()
    }
    return
  }
  if (button.id === 'restart') {
    if (standalone) return location.replace(location.href.split('#')[0])
    sessionStorage.removeItem(key)
    sessionStorage.removeItem('skyMotion')
    location.replace(location.pathname)
    return
  }
  if (d.mode) {
    stopTour()
    state.mode = d.mode
  } else if (d.question !== undefined) {
    state.question = Number(d.question)
    state.depth = 0
  } else if (d.next !== undefined) state.depth = (state.depth || 0) + 1
  else if (d.previous !== undefined) state.depth = Math.max(0, state.depth - 1)
  else return
  save()
  render()
  if (d.mode) view.querySelector('[data-mode][aria-pressed=true]').focus({ preventScroll: true })
  if (d.question !== undefined)
    view.querySelector('[data-question][aria-pressed=true]').focus({ preventScroll: true })
  if (
    d.next !== undefined ||
    d.previous !== undefined ||
    (d.question !== undefined && matchMedia('(max-width:720px)').matches)
  )
    $('.thread').scrollIntoView({ block: 'nearest' })
})
function positionView() {
  if (revealLibrary && $('.library')) $('.library').scrollIntoView()
  else window.scrollTo(0, 0)
  revealLibrary = false
}
window.addEventListener('hashchange', () => {
  modal.close()
  render()
  positionView()
})
render()
