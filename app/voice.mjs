import { paintOrb } from './orb.mjs'
import { prompts, byId } from './workspace.mjs'
import { levels, timing, audioSrc, intro, replay } from './narration.mjs'

function guidedLines() {
  const lines = []
  for (let q = prompts[0]; q; q = q.followUp) {
    const source = q.refs[lines.length === 0 || lines.length === 8 ? 1 : 0]
    lines.push({ text: q.question, source }, { text: q.answer, source })
  }
  return lines
}
const lines = replay ?? guidedLines()

export function voiceFrame(time) {
  const cue = Math.max(0, timing.findLastIndex(([start]) => start <= time))
  const turn = Math.floor(cue / 2)
  const reply = cue % 2 === 1
  const gap = time >= timing[cue][1]
  const waiting = !reply && cue + 1 < timing.length
  const phase = gap ? (waiting ? 'Thinking' : 'Listening') : reply ? 'Speaking' : 'Listening'
  return { turn, reply, phase, level: gap ? 0 : (levels[Math.floor(time * 30)] || 0) / 100 }
}

const clock = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0')
export function voice(view, model, playing) {
  view.innerHTML = `<section class="voiceStage" aria-label="Synthetic voice conversation">
    <div class="vHead"><a href="#home">‹ &nbsp; Home</a><span>Bike demand</span><small>${model} · Scripted replay</small></div>
    <div class="vScene">
      <div class="vArt"><canvas width="920" height="920" aria-hidden="true"></canvas>
        <span class="vPhase"></span></div>
      <div class="vScript">
        <small class="vWho"></small>
        <p class="vWords" aria-live="polite"></p>
        <button class="vSource"><span>Source</span><strong></strong> ↗</button>
      </div>
    </div>
    <div class="vControls">
      <button class="vPlay" aria-label="Play conversation">▶</button>
      <button class="vBack" aria-label="Previous exchange">❮</button>
      <span class="vClock"></span>
      <input type="range" min="0" max="65.4" step="0.05" value="0" aria-label="Conversation position">
      <span class="vDuration">1:05</span>
      <button class="vNext" aria-label="Next exchange">❯</button>
      <button class="vMute">Mute</button>
    </div>
    <p class="vFine">Synthetic notes and voices · No microphone or live model</p>
    <details class="vTranscript"><summary>Read the conversation</summary>
      ${lines.map((line, i) => `<p><button type="button">
        <span class="vStamp">${clock(timing[i][0])}</span>
        <span><b>${i % 2 ? 'Atlas' : 'Analyst'}</b> ${line.text}</span>
      </button></p>`).join('')}
    </details>
  </section>`
  const el = selector => view.querySelector(selector)
  const stage = el('.voiceStage'), canvas = el('canvas'), slider = el('input')
  const play = el('.vPlay'), mute = el('.vMute'), source = el('.vSource')
  const transcript = view.querySelectorAll('.vTranscript button')
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const audio = playing || new Audio(audioSrc)
  const position = () => Math.max(0, audio.currentTime - intro)
  const dialog = document.querySelector('dialog')
  let raf, previous, lastPhase, lastTime
  function draw() {
    cancelAnimationFrame(raf)
    const time = position()
    const { turn, reply, phase, level } = voiceFrame(time)
    const key = turn * 2 + Number(reply)
    if (key !== previous) {
      transcript[previous]?.removeAttribute('aria-current')
      transcript[key].setAttribute('aria-current', 'true')
      previous = key
      el('.vWho').textContent = (reply ? 'Atlas' : 'Analyst') + '   /   0' + (turn + 1)
      const line = lines[key]
      el('.vWords').textContent = line.text
      source.hidden = !line.source
      if (line.source) {
        source.dataset.note = line.source
        source.querySelector('strong').textContent = byId.get(line.source).name
      }
      el('.vNext').disabled = (turn + 1) * 2 >= lines.length
    }
    const label = audio.ended ? 'Complete' : audio.paused ? (time ? 'Paused' : 'Voice preview') : phase
    if (label !== lastPhase) {
      lastPhase = label
      stage.dataset.phase = label
      el('.vPhase').textContent = label
      play.textContent = audio.ended ? '↻' : audio.paused ? '▶' : 'Ⅱ'
      play.setAttribute('aria-label', (audio.ended ? 'Replay' : audio.paused ? 'Play' : 'Pause') + ' conversation')
      lastTime = undefined
    }
    if (lastTime === undefined || (!reduced.matches && time !== lastTime)) {
      paintOrb(canvas, phase, level, time, reduced.matches)
      lastTime = time
    }
    slider.value = time
    el('.vClock').textContent = clock(time)
    el('.vBack').disabled = time === 0
    if (!audio.paused && !audio.ended) raf = requestAnimationFrame(draw)
  }
  function seek(t) {
    audio.currentTime = intro + t + (t > 0 ? 0.00001 : 0)
    draw()
  }
  play.onclick = () => {
    if (!audio.paused && !audio.ended) return audio.pause()
    if (audio.ended || audio.currentTime < intro) seek(0)
    audio.play().catch(() => {
      if (stage.isConnected) el('.vFine').textContent = 'Could not play audio. Try again or read the exchange in Guided chat.'
    })
  }
  slider.oninput = () => seek(Number(slider.value))
  transcript.forEach((button, i) => {
    button.onclick = () => seek(timing[i][0])
  })
  for (const [selector, delta] of [['.vBack', -1], ['.vNext', 1]]) {
    el(selector).onclick = () => {
      const index = Math.max(0, Math.min(Math.floor((lines.length - 1) / 2), voiceFrame(position()).turn + delta))
      seek(timing[index * 2][0])
    }
  }
  mute.onclick = () => {
    audio.muted = !audio.muted
    mute.textContent = audio.muted ? 'Unmute' : 'Mute'
  }
  const pause = () => audio.pause()
  const overlay = new MutationObserver(() => { if (dialog.open) pause() })
  overlay.observe(dialog, { attributes: true, attributeFilter: ['open'] })
  window.addEventListener('pagehide', pause)
  audio.onplay = audio.onpause = audio.onended = audio.onseeked = draw
  audio.onloadedmetadata = () => {
    if (!Number.isFinite(audio.duration)) return
    slider.max = audio.duration - intro
    el('.vDuration').textContent = clock(audio.duration - intro)
  }
  if (audio.readyState) audio.onloadedmetadata()
  draw()
  if (playing && audio.paused) play.click()
  return () => {
    overlay.disconnect()
    window.removeEventListener('pagehide', pause)
    audio.onplay = audio.onpause = audio.onended = audio.onseeked = audio.onloadedmetadata = null
    pause()
    cancelAnimationFrame(raf)
  }
}
