import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'
import { projects, records } from '../app/workspace.mjs'

test('the Python snapshot contains exactly the public notes and their computed links', () => {
  const script = fileURLToPath(new URL('../tools/export_notes.mjs', import.meta.url))
  const snapshot = readFileSync(new URL('../atlas_core/data/notes.json', import.meta.url), 'utf8')
  assert.equal(execFileSync(process.execPath, [script], { encoding: 'utf8' }), snapshot)
  const notes = JSON.parse(snapshot)
  const sources = records.filter((r) => r.kind === 'note')
  assert.equal(notes.length, sources.length)
  for (const [i, note] of notes.entries()) {
    const source = sources[i]
    assert.deepEqual(note, {
      id: source.id,
      project: projects[source.project].name,
      title: source.name,
      text: source.text,
      links: source.links,
    })
  }
})
