// Same renderer for both clients. Only records can be selected. Mesh and gas are decorative.
const { sin, cos, PI, sqrt, hypot, abs, min, max, pow } = Math,
  tau = 2 * PI,
  clamp = (x, a, b) => min(b, max(a, x))
function seed(key) {
  let n = 2166136261
  for (const x of key) n = Math.imul(n ^ x.charCodeAt(0), 16777619)
  return () => (n = (Math.imul(n, 1664525) + 1013904223) >>> 0) / 4294967296
}

// A stable per-record seed preserves location across filters, sorting and switches.
export function geometry(items, mode, surface) {
  const brain = mode === 'claude'
  const points = items.map((o) => {
    const r = seed(mode + ':' + o.kind + ':' + o.id)
    let x, y, z
    if (brain) {
      if (surface) {
        const roll = r()
        ;({ x, y, z } = surface(roll < 0.88 ? 0 : roll < 0.97 ? 1 : 2, true, r))
      } else {
        const h = 2 * r() - 1,
          theta = r() * tau
        x = cos(theta) * sqrt(1 - h * h)
        y = h * 0.64
        z = sin(theta) * sqrt(1 - h * h) * 0.55
      }
    } else {
      const d = 0.12 + 0.84 * r() ** 0.68,
        a = (Math.floor(r() * 4) * tau) / 4 + 4.4 * d + 0.42 + (r() + r() - 1) * 0.26
      x = cos(a) * d
      y = sin(a) * d
      z = (r() + r() - 1) * 0.11
    }
    return { x, y, z, o, note: o.kind === 'note', phase: r() * tau }
  })
  const index = new Map(points.filter((p) => p.note).map((p) => [p.o.id, p]))
  const edges = []
  for (const point of index.values())
    for (const id of point.o.links || []) {
      if (point.o.id < id && index.has(id)) edges.push([point, index.get(id)])
    }
  return { points, edges }
}
const backgrounds = new Map()
function field(phone) {
  if (backgrounds.has(phone)) return backgrounds.get(phone)
  function rand(seed) {
    return () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296
  }
  const r = rand(920),
    normal = () => r() + r() + r() + r() - 2
  const color = [
    '139,188,255',
    '173,155,255',
    '119,232,250',
    '224,241,255',
    '121,255,231',
    '211,177,255',
  ]
  const lights = color.map((a) => {
    const pic = document.createElement('canvas')
    pic.width = pic.height = 96
    const d = pic.getContext('2d'),
      g = d.createRadialGradient(48, 48, 0, 48, 48, 48)
    for (const [x, y] of [
      [0, 1],
      [0.07, 0.79],
      [0.16, 0.44],
      [0.32, 0.16],
      [0.59, 0.038],
      [1, 0],
    ])
      g.addColorStop(x, 'rgba(' + a + ',' + y + ')')
    d.fillStyle = g
    d.fillRect(0, 0, 96, 96)
    return pic
  })
  const P = (x, y, z) => ({ x, y, z, X: 0, Y: 0, d: 0, q: 1 })
  // Sample three volumes, plus the ridges on the outer cortex.
  const paths = [
    'M55 248 C31 239 25 203 42 181 Q38 157 69 135 Q69 111 102 96 Q109 74 149 66 Q167 40 206 43 Q235 18 273 31 Q306 12 343 32 Q374 23 406 48 Q445 44 474 78 Q511 80 527 119 Q556 129 558 165 Q585 185 578 218 Q598 248 580 271 Q586 303 550 319 Q530 340 492 327 Q469 339 434 325 Q400 342 357 329 Q334 341 305 334 Q282 353 245 342 Q198 344 186 316 Q161 297 177 273 Q152 286 125 275 Q101 286 82 268 Q60 269 55 248Z',
    'M364 344 Q389 326 418 337 Q444 325 481 338 Q510 329 530 345 Q547 363 524 384 Q521 409 488 410 Q463 428 435 416 Q406 421 384 399 Q361 393 364 370 Q347 356 364 344Z',
    'M285 323 C321 361 301 364 333 389 Q351 403 373 454 L403 456 Q382 406 387 383 Q354 381 361 337Z',
  ]
  const folds = [
    'M269 29 C247 66 296 60 265 101 S268 142 285 160 Q300 176 278 201',
    'M311 29 C293 72 345 77 318 115 S335 181 313 202',
    'M355 39 Q389 81 360 114 C330 148 364 173 395 155 S433 172 427 201',
    'M66 137 Q120 106 151 136 S200 160 226 122 Q250 102 228 80 Q201 62 172 86',
    'M106 96 Q145 87 176 108 Q192 121 204 98',
    'M42 182 C79 197 82 146 118 161 Q135 167 124 198 Q106 228 76 209',
    'M86 266 C128 248 137 266 163 222 S206 220 219 182 Q232 159 255 172',
    'M175 277 C182 245 214 251 239 225 S316 247 363 203 Q380 190 394 215',
    'M190 307 Q202 271 234 275 C264 282 269 239 310 255 S379 232 400 245',
    'M247 340 Q234 304 276 298 C307 297 322 265 355 285 S417 273 437 249 Q455 232 473 251',
    'M340 329 Q348 305 381 313 Q412 321 447 291 T501 300 Q526 316 546 296',
    'M401 55 Q385 93 416 116 T473 162 Q489 188 535 176',
    'M475 83 Q459 112 497 132 Q522 158 550 147',
    'M573 220 Q536 204 493 215 Q472 228 447 202',
    'M576 271 Q540 242 499 267',
    'M125 195 Q160 192 166 160',
    'M362 354 Q430 380 517 348 M367 368 Q445 395 530 361 M378 382 Q449 411 518 379 M400 401 Q457 422 505 396',
  ]
  const outlines = paths.map((x) => new Path2D(x))
  const regions = [
    [27, 22, 566, 329, 319, 186, 287, 167, 0.6],
    [351, 328, 190, 96, 445, 374, 100, 52, 0.28],
    [283, 320, 122, 138, 352, 390, 77, 82, 0.12],
  ]
  function volume(x, y, i, side) {
    const [, , , , a, b, u, v, d] = regions[i]
    const factor = sqrt(max(0.009, 1 - ((x - a) / u) ** 2 - ((y - b) / v) ** 2))
    return P((x - 306) / 290, (y - 239) / 290, side * d * factor)
  }
  const surface = document.createElement('canvas').getContext('2d')
  function sample(i, outer = false, rnd = r) {
    const [a, b, u, v] = regions[i]
    let x, y
    do {
      x = a + rnd() * u
      y = b + rnd() * v
    } while (!surface.isPointInPath(outlines[i], x, y))
    return volume(x, y, i, (rnd() < 0.5 ? 1 : -1) * (outer ? 0.94 + 0.06 * rnd() : rnd() ** 0.48))
  }
  const clouds = [[], []],
    webs = [[], []],
    ridges = []
  for (const [i, d] of [...paths, ...folds].entries()) {
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path')
    path.setAttribute('d', d)
    const len = path.getTotalLength(),
      border = i < 3
    for (const sign of [-1, 1]) {
      let prev
      for (let j = 0; j <= len; j += border ? 2.5 : 3.4) {
        const pos = path.getPointAtLength(j),
          x = pos.x + normal() * 2.6,
          y = pos.y + normal() * 2.6
        const p = volume(
          x,
          y,
          border ? i : i === paths.length + folds.length - 1 ? 1 : 0,
          sign * (border ? 0.62 : 1),
        )
        p.size = 0.55 + r() ** 3 * 1.03
        p.tone = i % 3
        p.light = (border ? 0.74 : 0.5) * (0.33 + r() * 0.67)
        if (prev && hypot(prev.x - p.x, prev.y - p.y) < 0.05) ridges.push([prev, p, border])
        prev = p
        clouds[1].push(p)
      }
    }
  }
  function galaxy(a, d, s = 1) {
    const v = (a * tau) / 4 + 4.4 * d + 0.42 + normal() * (0.12 + 0.108 * d) * s
    return P(cos(v) * d, sin(v) * d, normal() * (0.086 - 0.055 * d) * s)
  }
  for (let mode = 0; mode < 2; mode++) {
    const collection = clouds[mode],
      mesh = []
    for (let i = 0; i < (phone ? (mode ? 1800 : 4300) : mode ? 4200 : 9600); i++) {
      const p = mode
        ? sample(i % 100 < 87 ? 0 : i % 100 < 97 ? 1 : 2, i % 3 !== 0)
        : galaxy(i % 4, 0.012 + r() ** 1.01 * 1.04, i % 7 === 0 ? 3.85 : 1.08)
      p.size = 0.34 + r() ** 4 * 1.24
      p.light = 0.17 + 0.76 * r() ** 2
      p.tone = [0, 1, 0, 3, 2][i % 5]
      if (i < (mode ? 630 : 730)) mesh.push(p)
      collection.push(p)
    }

    // Spatial buckets for the fixed underlying mesh.
    const grid = new Map()
    for (const p of mesh) {
      const x = Math.floor(p.x * 4),
        y = Math.floor(p.y * 4),
        z = Math.floor(p.z * 4),
        near = []
      for (let i = x - 1; i <= x + 1; i++)
        for (let j = y - 1; j <= y + 1; j++)
          for (let k = z - 1; k <= z + 1; k++) {
            for (const a of grid.get([i, j, k].join()) || []) {
              const d = (p.x - a.x) ** 2 + (p.y - a.y) ** 2 + (p.z - a.z) ** 2
              if (d < (mode ? 0.051 : 0.044)) near.push({ a, d })
            }
          }
      for (const { a } of near.sort((a, b) => a.d - b.d).slice(0, 3)) webs[mode].push([p, a, r()])
      const key = [x, y, z].join()
      if (!grid.has(key)) grid.set(key, [])
      grid.get(key).push(p)
    }
  }
  const result = { clouds, webs, ridges, sample, lights, color, P }
  backgrounds.set(phone, result)
  return result
}
// Work in CSS pixels so a pinch keeps its initial focal point under the fingers.
export function mapCamera(width, height, phone) {
  const limit = phone ? 5 : 2.5
  let z = 1,
    x = 0,
    y = 0
  function view() {
    return { z, x, y }
  }
  function resize(w, h) {
    width = w
    height = h
    return move(z, x, y)
  }
  function move(scale, dx, dy) {
    z = clamp(scale, 0.64, limit)
    const extent = Math.min(width, height) * Math.max(0, z - 1) * 0.55
    x = clamp(dx, -extent, extent)
    y = clamp(dy, -extent, extent)
    return view()
  }
  function focus(base, ratio, start, end = start) {
    const next = clamp(base.z * ratio, 0.64, limit),
      r = next / base.z
    return move(
      next,
      end.x - width / 2 - (start.x - width / 2 - base.x) * r,
      end.y - height * 0.51 - (start.y - height * 0.51 - base.y) * r,
    )
  }
  return { view, move, resize, focus, limit }
}
// The portable demo can run in browsers with site storage disabled.
let motionSetting
function motionPreference(value) {
  if (value) motionSetting = value
  try {
    if (value) sessionStorage.setItem('skyMotion', value)
    else return sessionStorage.getItem('skyMotion')
  } catch {
    return motionSetting
  }
}

export function orbit({
  box,
  canvas: cv,
  motion,
  items,
  mode,
  select,
  detail,
  miss = () => {},
  onZoom = () => {},
  activity = () => false,
}) {
  const phone = box.classList.contains('radar'),
    brain = mode === 'claude'
  const { clouds, webs, ridges, sample, lights, color, P } = field(phone)
  const c = cv.getContext('2d'),
    reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const { points, edges } = geometry(items, mode, sample)
  let active = points,
    shown = new Set(points),
    hot = null,
    t = 0,
    w,
    h,
    R,
    last = 0,
    drag,
    yaw = 0,
    tilt = 0,
    frame,
    visible = true
  let spin = motionPreference() !== 'pause' && !reduced.matches
  const camera = mapCamera(0, 0, phone)
  let previousZoom
  const bins = new Map(),
    tip = document.createElement('div')
  tip.className = 'orbitTip'
  tip.hidden = true
  box.append(tip)
  const glowFactor = () => (active.length > 1600 ? 0.53 : active.length > 300 ? 0.78 : 1)
  function glow(x, y, s, k, a) {
    c.globalAlpha = min(1, a)
    c.drawImage(lights[k], x - s, y - s, 2 * s, 2 * s)
  }
  function line(a, b) {
    c.beginPath()
    c.moveTo(a.X, a.Y)
    c.lineTo(b.X, b.Y)
    c.stroke()
  }
  function dot(x, y, s) {
    c.beginPath()
    c.arc(x, y, s, 0, tau)
    c.fill()
  }
  function draw() {
    if (!w || !h) return
    const { z: zoom, x: offsetX, y: offsetY } = camera.view()
    if (previousZoom !== zoom) {
      previousZoom = zoom
      onZoom(zoom, camera.limit)
    }
    const k = +brain,
      angle = yaw + (brain ? 0.21 * sin(0.3 * t) : 0.056 * t),
      b = tilt + (brain ? 0.04 * sin(0.45 * t) : 0.895 + 0.036 * sin(0.34 * t))
    const u = cos(angle),
      v = sin(angle),
      l = cos(b),
      s = sin(b),
      radius = R * zoom
    const m = cos(brain ? 0 : -0.237),
      n = sin(brain ? 0 : -0.237),
      cx = w / 2 + offsetX,
      cy = h * 0.51 + offsetY
    const weight = clamp(sqrt(radius / 308), 0.78, 1.32),
      target = hot
    function project(p) {
      const x = brain ? p.x * u + p.z * v : p.x * u - p.y * v,
        y = brain ? p.y : p.x * v + p.y * u
      const z = brain ? p.z * u - p.x * v : p.z,
        dy = y * l - z * s
      p.d = y * s + z * l
      p.q = 5.8 / (5.8 - p.d)
      p.X = cx + (x * m - dy * n) * radius * p.q
      p.Y = cy + (x * n + dy * m) * radius * p.q
    }
    c.clearRect(0, 0, w, h)
    c.globalCompositeOperation = 'lighter'
    glow(cx, cy, radius * 1.48, 0, brain ? 0.17 : 0.12)
    if (!brain) {
      c.save()
      c.translate(cx, cy)
      c.rotate(-0.237)
      c.scale(1, max(0.14, abs(l)))
      glow(0, 0, radius * 1.15, 0, 0.29)
      glow(0, 0, radius * 0.55, 1, 0.2)
      glow(0, 0, radius * 0.24, 0, 0.51)
      glow(0, 0, radius * 0.1, 3, 0.65)
      c.restore()
      for (let i = 0; i < 4; i++)
        for (let j = 1; j < 51; j++) {
          const d = j / 52,
            a = (i * tau) / 4 + 4.4 * d + 0.42,
            p = P(cos(a) * d, sin(a) * d, 0)
          project(p)
          glow(p.X, p.Y, radius * (0.095 + d * 0.17), i % 2, 0.097 * (1 - d * 0.71))
        }
    } else {
      glow(cx - 44, cy - radius * 0.18, radius * 1.04, 0, 0.16)
      glow(cx + radius * 0.45, cy - 0.09 * radius, 0.78 * radius, 1, 0.27)
    }
    c.fillStyle = '#cae4ff'
    for (const p of clouds[k]) {
      project(p)
      const a = p.size * weight * p.q,
        light = p.light * clamp(0.79 + 0.53 * p.d, 0.16, 1.2) * (target ? 0.6 : 1)
      c.globalAlpha = light
      c.fillRect(p.X - a * 0.5, p.Y - a * 0.5, a, a)
      if (a > 1.14) glow(p.X, p.Y, a * 4, p.tone, light * 0.57)
    }
    c.lineWidth = 0.62 * weight
    for (const [a, d, j] of webs[k]) {
      const f = max(0.18, 0.85 + (a.d + d.d) * 0.52)
      c.strokeStyle = 'rgb(' + color[a.tone] + ')'
      c.globalAlpha = (0.05 + 0.19 * j) * f * (target ? 0.46 : 1)
      line(a, d)
      if (j > 0.96) {
        const t1 = (j * 100 + t * 0.33) % 1
        glow(a.X + (d.X - a.X) * t1, a.Y + (d.Y - a.Y) * t1, 4 * weight, 3, 0.67 * sin(PI * t1))
      }
    }
    if (brain) {
      c.lineWidth = weight * 0.9
      for (const [a, d, edge] of ridges) {
        c.strokeStyle = edge ? '#94caff' : '#94aaff'
        c.globalAlpha = (edge ? 0.38 : 0.32) * (0.65 + 0.64 * a.d) * (target ? 0.57 : 1)
        line(a, d)
      }
    }
    active.forEach(project)
    bins.clear()
    const scale = glowFactor()
    const connected = new Set(target?.links || [])
    for (const [a, d] of edges) {
      if (!shown.has(a) || !shown.has(d)) continue
      const focus = target === a.o || target === d.o
      if (!focus && active.length > 1400) continue
      c.globalAlpha = focus ? 0.72 : target ? 0.01 : 0.056 * scale
      c.lineWidth = focus ? 1 : 0.58
      c.strokeStyle = '#96ecff'
      line(a, d)
    }
    for (const p of active) {
      const key = Math.floor(p.X / 32) + ':' + Math.floor(p.Y / 32)
      if (!bins.has(key)) bins.set(key, [])
      bins.get(key).push(p)
    }
    for (const p of active) {
      const x = p.X,
        y = p.Y,
        on = p.o === target,
        related = target && connected.has(p.o.id)
      const a = (phone ? 1.45 : 1) * (on ? 4.2 : (p.note ? 2.62 : 2.12) * scale) * weight * p.q,
        kind = p.note ? 4 : 5
      const power =
        (on || related ? 1 : target ? 0.36 : 0.91 + 0.09 * cos(t + p.phase)) *
        clamp(0.9 + 0.32 * p.d, 0.55, 1)
      if (scale > 0.6 || on || related) glow(x, y, a * 7, kind, power * 0.47)
      glow(x, y, a * 3, kind, power * 0.73)
      c.globalAlpha = power
      c.fillStyle = 'rgb(' + color[kind] + ')'
      if (p.note) dot(x, y, a)
      else {
        c.beginPath()
        c.moveTo(x, y - a * 1.45)
        c.lineTo(x + a, y)
        c.lineTo(x, y + a * 1.45)
        c.lineTo(x - a, y)
        c.closePath()
        c.fill()
      }
      c.fillStyle = '#f7ffff'
      dot(x, y, a * 0.56)
      if (on) {
        c.globalAlpha = 1
        c.strokeStyle = '#fff'
        c.lineWidth = 1
        c.beginPath()
        c.arc(x, y, 10, 0, tau)
        c.stroke()
      }
    }
    c.globalCompositeOperation = 'source-over'
    c.globalAlpha = 1
  }
  function size() {
    w = box.clientWidth
    h = box.clientHeight
    camera.resize(w, h)
    const d = min(2, max(1, devicePixelRatio || 1))
    cv.width = Math.round(w * d)
    cv.height = Math.round(h * d)
    c.setTransform(d, 0, 0, d, 0, 0)
    R = brain ? min(w * (phone ? 0.47 : 0.449), h * 0.545) : min(w * (phone ? 0.45 : 0.438), h * 0.596)
    draw()
  }
  function near(e) {
    const rect = cv.getBoundingClientRect(),
      x = e.clientX - rect.left,
      y = e.clientY - rect.top
    let best = null,
      r = phone ? 24 : e.pointerType === 'touch' ? 20 : 11
    for (let i = Math.floor(x / 32) - 1; i <= Math.floor(x / 32) + 1; i++)
      for (let j = Math.floor(y / 32) - 1; j <= Math.floor(y / 32) + 1; j++)
        for (const p of bins.get(i + ':' + j) || []) {
          const d = hypot(p.X - x, p.Y - y)
          if (d < r) {
            r = d
            best = p
          }
        }
    return best
  }
  function highlight(p) {
    if (hot === p?.o) return
    hot = p?.o || null
    tip.hidden = !hot
    cv.style.cursor = hot ? 'pointer' : 'grab'
    if (hot) {
      tip.textContent =
        hot.name + ' · ' + (hot.kind === 'note' ? (hot.links || []).length + ' linked' : 'Skill')
      tip.style.left = clamp(p.X - tip.offsetWidth / 2, 8, w - tip.offsetWidth - 8) + 'px'
      tip.style.top = max(4, p.Y - tip.offsetHeight - 16) + 'px'
    }
    draw()
  }
  function reset() {
    t = yaw = tilt = 0
    camera.move(1, 0, 0)
    highlight(null)
    draw()
  }
  let timer
  const fingers = new Map()
  function local(e) {
    const rect = cv.getBoundingClientRect()
    return { x: e.clientX - rect.left, y: e.clientY - rect.top }
  }
  function span() {
    const [a, b] = fingers.values()
    return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, length: max(1, hypot(a.x - b.x, a.y - b.y)) }
  }
  function startDrag(moved) {
    const first = fingers.values().next().value
    drag = first
      ? { ...first, yaw, tilt, base: camera.view(), moved, pinch: fingers.size === 2 ? span() : null }
      : null
  }
  function magnify(ratio, at = { x: w / 2, y: h * 0.51 }) {
    camera.focus(camera.view(), ratio, at)
    highlight(null)
    draw()
  }
  cv.onpointerdown = (e) => {
    if (e.button !== 0 || fingers.size >= 2) return
    clearTimeout(timer)
    fingers.set(e.pointerId, local(e))
    cv.setPointerCapture(e.pointerId)
    startDrag(fingers.size > 1)
  }
  cv.onpointermove = (e) => {
    if (!fingers.has(e.pointerId)) {
      if (e.pointerType === 'mouse' && !drag) highlight(near(e))
      return
    }
    const pos = local(e)
    fingers.set(e.pointerId, pos)
    if (drag.pinch) {
      const end = span()
      camera.focus(drag.base, end.length / drag.pinch.length, drag.pinch, end)
    } else {
      const dx = pos.x - drag.x,
        dy = pos.y - drag.y
      if (hypot(dx, dy) > (e.pointerType === 'touch' ? 9 : 5)) drag.moved = true
      if (!drag.moved) return
      if (phone && drag.base.z > 1) camera.move(drag.base.z, drag.base.x + dx, drag.base.y + dy)
      else {
        yaw = drag.yaw + (dx * 4) / w
        tilt = drag.tilt + (dy * 3) / h
      }
    }
    highlight(null)
    draw()
  }
  function finish(e, cancel) {
    if (!fingers.delete(e.pointerId)) return
    const tap = !cancel && !drag.moved && !fingers.size
    const point = tap && near(e)
    startDrag(true)
    highlight(null)
    clearTimeout(timer)
    if (point) {
      if (phone) select(point.o)
      else timer = setTimeout(() => select(point.o), 240)
    } else if (tap && phone) miss()
  }
  cv.onpointerup = (e) => finish(e, false)
  cv.onpointercancel = cv.onlostpointercapture = (e) => finish(e, true)
  cv.onpointerleave = () => highlight(null)
  cv.ondblclick = () => {
    clearTimeout(timer)
    reset()
  }
  cv.onwheel = (e) => {
    if (e.ctrlKey || e.metaKey) return
    e.preventDefault()
    magnify(Math.exp(-e.deltaY * 0.00145), local(e))
  }
  cv.tabIndex = 0
  cv.removeAttribute('aria-hidden')
  cv.setAttribute(
    'aria-label',
    'Rotate with arrows, plus or minus to zoom, Home to reset. Search to select a record.',
  )
  cv.onkeydown = (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') yaw += e.key === 'ArrowLeft' ? -0.14 : 0.14
    else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') tilt += e.key === 'ArrowUp' ? -0.14 : 0.14
    else if (['+', '=', '-'].includes(e.key)) magnify(e.key === '-' ? 1 / 1.25 : 1.25)
    else if (e.key === 'Home') reset()
    else return
    e.preventDefault()
    draw()
  }
  function label() {
    motion.dataset.paused = String(!spin)
    motion.title = spin ? 'Pause motion' : 'Play motion'
    motion.setAttribute('aria-label', motion.title)
  }
  motion.onclick = () => {
    spin = !spin
    motionPreference(spin ? 'play' : 'pause')
    label()
  }
  function prefer() {
    spin = !reduced.matches
    label()
  }
  reduced.addEventListener('change', prefer)
  function loop(now) {
    if (
      spin &&
      (!phone || camera.view().z <= 1) &&
      visible &&
      !document.hidden &&
      !detail?.open &&
      !drag &&
      !hot &&
      now - last > 39
    ) {
      t += min(0.07, (now - last) / 1000) * (activity() ? 1.5 : 1)
      last = now
      draw()
    }
    frame = requestAnimationFrame(loop)
  }
  const ro = new ResizeObserver(size),
    io = new IntersectionObserver((e) => {
      visible = e[0].isIntersecting
    })
  ro.observe(box)
  io.observe(box)
  label()
  size()
  frame = requestAnimationFrame(loop)
  function stop() {
    cancelAnimationFrame(frame)
    clearTimeout(timer)
    ro.disconnect()
    io.disconnect()
    tip.remove()
    reduced.removeEventListener('change', prefer)
    fingers.clear()
    cv.onlostpointercapture =
      cv.onpointerdown =
      cv.onpointerup =
      cv.onpointercancel =
      cv.onpointermove =
      cv.onpointerleave =
      cv.onwheel =
      cv.ondblclick =
      cv.onkeydown =
      motion.onclick =
        null
  }
  stop.filter = (list) => {
    const ids = new Set(list)
    active = points.filter((p) => ids.has(p.o))
    shown = new Set(active)
    highlight(null)
    draw()
  }
  stop.zoom = magnify
  stop.reset = reset
  return stop
}
