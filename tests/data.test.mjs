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
  for (const q of prompts) {
    assert.ok(q.question && q.answer && q.next && q.refs.length)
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
