// Emit public note fields only. The browser also exports scripted conversations.
import { projects, records } from '../app/workspace.mjs'

const notes = records
  .filter((record) => record.kind === 'note')
  .map(({ id, project, name, text, links }) => ({
    id,
    project: projects[project].name,
    title: name,
    text,
    links,
  }))

console.log(JSON.stringify(notes, null, 2))
