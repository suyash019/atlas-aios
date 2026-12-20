import { test } from 'node:test'
import assert from 'node:assert/strict'
import { timing, levels, audioSrc } from '../app/narration.mjs'
import { voiceFrame } from '../app/voice.mjs'
import { prompts } from '../app/workspace.mjs'

test('the offline track follows the guided questions, replies and thinking gaps', () => {
  assert.match(audioSrc, /^data:audio\/mpeg;base64,/)
  let count = 0
  for (let q = prompts[0]; q; q = q.followUp) count++
  assert.equal(timing.length, count * 2)
  assert.ok(levels.every(v => v >= 0 && v <= 100))
  assert.ok(levels.length / 30 >= timing.at(-1)[1])
  for (const [i, [start, end]] of timing.entries()) {
    assert.ok(start < end && (i === 0 || start > timing[i - 1][1]))
    const frame = voiceFrame(start)
    assert.equal(frame.turn, Math.floor(i / 2))
    assert.equal(frame.phase, i % 2 ? 'Speaking' : 'Listening')
    assert.ok(levels.slice(Math.ceil(start * 30), Math.floor(end * 30)).some(v => v > 20))
    assert.equal(voiceFrame(end).phase, i % 2 ? 'Listening' : 'Thinking')
    assert.equal(voiceFrame(end).level, 0)
  }
})
