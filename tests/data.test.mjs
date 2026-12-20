import test from 'node:test'
import assert from 'node:assert/strict'
import { projects, records, byId, tasks, prompts, activity } from '../app/workspace.mjs'
import { geometry, mapCamera } from '../app/sky.mjs'
test('the sample workspace has no broken routes or citations', () => {
  assert.equal(records.length, byId.size)
  for (const r of records) {
    assert.ok(projects[r.project] && r.name && r.text)
    for (const id of r.links) assert.ok(byId.get(id)?.kind === 'note')
  }
  assert.equal(new Set(tasks.map((t) => byId.get(t.source).project)).size, projects.length)
  for (const start of prompts)
    for (let q = start; q; q = q.followUp) {
      assert.ok(q.question && q.answer && q.refs.length >= 2 && (start === prompts[0] || q.next))
      for (const id of q.refs) assert.equal(byId.get(id).kind, 'note')
    }
  for (const a of activity) {
    assert.equal(a.days.length, 84)
    assert.ok(a.days.every((n) => Number.isInteger(n) && n >= 0))
  }
})
test('both maps preserve records, stable positions and unique note edges', () => {
  for (const mode of ['codex', 'claude']) {
    const { points, edges } = geometry(records, mode)
    assert.deepEqual(
      points.map((p) => p.o),
      records,
    )
    assert.deepEqual(points.slice(0, 5), geometry(records.slice(0, 5), mode).points)
    const links = records.filter((r) => r.kind === 'note').flatMap((r) => r.links)
    assert.equal(edges.length * 2, links.length)
    assert.ok(edges.every(([a, b]) => a.o.links.includes(b.o.id) && b.o.links.includes(a.o.id)))
  }
})
test('camera preserves focus and bounds zoom', () => {
  const c = mapCamera(400, 200, false)
  assert.deepEqual(c.focus(c.view(), 2, { x: 210, y: 102 }), { z: 2, x: -10, y: 0 })
  assert.equal(c.move(100, 0, 0).z, c.limit)
  assert.equal(c.move(1, 100, 100).x, 0)
})

test('the rain counterexample reproduces the cited weekly errors', () => {
  const mean = (dry, wet) => (144 * dry + 24 * wet) / 168
  assert.ok(Math.abs(mean(5.45, 10) - 6.1) < 1e-12)
  assert.ok(Math.abs(mean(6.3, 7) - 6.4) < 1e-12)
  assert.equal(records.filter((r) => r.kind === 'note').length, 80)
  assert.ok(byId.get('weighted').text.includes('144 × 5.45'))
})

test('the conversation follows the decision through to the week eight test', () => {
  const turns = []
  for (let q = prompts[0]; q; q = q.followUp) turns.push(q)
  assert.deepEqual(
    turns.map((q) => q.refs[0]),
    ['slices', 'rain', 'sample', 'weather', 'lag', 'switchtest'],
  )
  assert.match(turns[2].answer, /separate score/)
  assert.match(turns.at(-1).answer, /week eight/)
})
