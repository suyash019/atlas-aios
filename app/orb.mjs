// A latitude mesh on a rippling sphere. Time comes from the caller so paused
// audio, scrubbing and the recorded walkthrough produce the same frame.
export function paintOrb(canvas, phase, level, seconds, reduced = false) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  const size = canvas.width
  const t = reduced ? 0 : seconds
  const power = reduced ? 0 : Math.min(1, Math.max(0, level))
  const speaking = phase === 'Speaking'
  const thinking = phase === 'Thinking'
  const small = size < 400
  const density = small ? 40 : 86
  const colors = thinking ? ['#ffc4ed', '#ae8cff', '#7192ff']
    : speaking ? ['#89fff0', '#55cfff', '#917bff'] : ['#d7caff', '#a28cff', '#6ee1ff']
  ctx.clearRect(0, 0, size, size)
  ctx.save()
  ctx.translate(size / 2, size / 2)
  ctx.scale(size / 500, size / 500)
  const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, 245)
  glow.addColorStop(0, colors[2] + '10')
  glow.addColorStop(.54, colors[1] + '24')
  glow.addColorStop(1, colors[1] + '00')
  ctx.fillStyle = glow
  ctx.fillRect(-250, -250, 500, 500)
  ctx.globalCompositeOperation = 'lighter'
  const tilt = .42 + Math.sin(t * .53) * .19
  const cos = Math.cos(tilt), sin = Math.sin(tilt)
  const scale = 147 + 4 * Math.sin(t * 2) + power * 17
  ctx.rotate(-.43 + .12 * Math.sin(t * .46))
  for (let j = 0; j < density; j++) {
    const lat = (j / density - .5) * Math.PI
    const y = Math.sin(lat), radius = Math.cos(lat)
    const count = Math.ceil(2.35 * density * radius)
    ctx.fillStyle = colors[Math.floor(3 * j / density)]
    for (let i = 0; i < count; i++) {
      const angle = 2 * Math.PI * i / count + t * .24 + lat * .7
      const x = radius * Math.cos(angle), z = radius * Math.sin(angle)
      const wave = Math.sin(4 * angle + 6 * lat - 2 * t) * radius
      const swell = Math.cos(3 * angle - 7 * lat + 1.65 * t) * radius
      const r = scale + (10 + 13 * power) * wave + (9 + 7 * power) * swell
      const height = y * r + 12 * wave
      const depth = z * r * cos + height * sin
      const perspective = 840 / (840 - depth)
      const dot = (small ? 3.2 : 1.48) * perspective * (1 + wave * .26)
      ctx.globalAlpha = Math.min(.95, .19 + .51 * (depth / 400 + .5) ** 2 + .24 * wave ** 2)
      ctx.fillRect(x * r * perspective, (height * cos - z * r * sin) * perspective, dot, dot)
    }
  }
  // Orbital trails accelerate while the response is pending.
  for (let k = 0; k < 3; k++) {
    ctx.save()
    ctx.rotate(.13 * k + .06 * Math.sin(t + k))
    ctx.fillStyle = colors[k]
    const path = 213 + k * 5 + 6 * power
    for (let i = 0; i < 300; i++) {
      const u = i / 300
      const a = k * 2.094 + t * (thinking ? 1.85 : .65) - u * 4
      const x = path * Math.cos(a), y = path * (.22 + k * .06) * Math.sin(a)
      ctx.globalAlpha = (1 - u) ** 2 * (y < 0 && Math.abs(x) < scale ? .16 : .89)
      const d = i < 3 ? 4.5 : small ? 2 : 1.35
      ctx.fillRect(x, y, d, d)
    }
    ctx.restore()
  }
  ctx.restore()
}
