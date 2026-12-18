// Runs in memory with `claude plugin test mods/chat-status`: the app's session list is faked, nothing real is read.
import type { On } from 'claude-code'
import { expect, mock, test } from 'claude-code/testing'

type Kit = Parameters<Parameters<typeof test>[1]>[0]
type Rows = Array<Record<string, unknown>>

/** The app beneath the mod, in memory. `rows` is what its session list says; change it between reads. */
function world(on: On, list: { rows: Rows }, env: Record<string, string> = {}) {
  let calls = 0
  const clock = mock.clock(on, { now: Date.parse('2026-01-05T12:00:00Z') })
  mock.env(on, env)
  mock.store(on)
  const text = (t: string) => ({ value: { isError: false, content: [{ type: 'text', text: t }] } }) as never
  on('mcp.call', (_, e) => {
    if (e.tool === 'list_sessions') {
      calls += 1
      return text(JSON.stringify(list.rows))
    }
    return text('')
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  return { clock, calls: () => calls }
}

const row = (sessionId: string, title: string, state: string | undefined, at: string, isRunning = false) => ({
  sessionId,
  title,
  isRunning,
  state,
  lastActivityAt: at,
})

/** What the band draws, as one string. */
async function drawn($: Kit): Promise<string> {
  const ui = await $.ui.mount({ plugin: 'chat-status', surface: 'desktop', component: 'AbovePrompt', props: {} as never })
  const texts = (await ui.findAll({ type: 'Text' })) as unknown[]
  await ui.unmount()
  return JSON.stringify(texts)
}

test('the band names chats waiting on you (longest-waiting first), working chats and finished ones', async ($, on) => {
  const list = {
    rows: [
      row('local_1', 'Job: video A', 'working', '2026-01-05T11:59:00Z', true),
      row('local_2', 'UGC', 'needs_input', '2026-01-05T11:58:00Z'),
      row('local_3', 'Personal brand', 'needs_input', '2026-01-05T11:50:00Z', true),
      row('local_4', 'Scheduler', 'idle', '2026-01-05T11:35:00Z'),
      row('local_5', 'Old job', 'idle', '2026-01-05T09:00:00Z'),
    ],
  }
  const w = world(on, list)
  await $.session.start({ cwd: '/work', surface: 'desktop', isInteractive: true })
  await w.clock.settle()
  const band = await drawn($)
  expect(band.includes('2 need you')).toBe(true)
  expect(band.includes('Personal brand  ·  UGC')).toBe(true)
  expect(band.includes('1 working')).toBe(true)
  expect(band.includes('Scheduler (25m ago)')).toBe(true)
  expect(band.includes('Old job')).toBe(false) // finished too long ago
})

test('once you answer, the line goes at the next read: nothing can go stale', async ($, on) => {
  const list = { rows: [row('local_2', 'UGC', 'needs_input', '2026-01-05T11:58:00Z')] }
  const w = world(on, list)
  await $.session.start({ cwd: '/work', surface: 'desktop', isInteractive: true })
  await w.clock.settle()
  expect((await drawn($)).includes('1 needs you')).toBe(true)
  list.rows = [row('local_2', 'UGC', 'working', '2026-01-05T12:00:00Z', true)]
  await w.clock.advance(20_000)
  const band = await drawn($)
  expect(band.includes('need')).toBe(false)
  expect(band.includes('1 working')).toBe(true)
})

test('nothing to show, nothing drawn', async ($, on) => {
  const w = world(on, { rows: [row('local_5', 'Old job', 'idle', '2026-01-05T09:00:00Z')] })
  on('ui.render', () => h('Text', {}, 'APP') as never) // what the app itself draws, beneath the plugin
  await $.session.start({ cwd: '/work', surface: 'desktop', isInteractive: true })
  await w.clock.settle()
  const band = await drawn($)
  expect(band.includes('APP')).toBe(true) // the app's own drawing passes through untouched
  expect(band.includes('Finished') || band.includes('working') || band.includes('need')).toBe(false)
})

test('headless runs never ask the app for anything', async ($, on) => {
  const w = world(on, { rows: [] }, { HEADMASTER_HEADLESS: '1' })
  await $.session.start({ cwd: '/work', surface: null, isInteractive: false })
  await w.clock.advance(120_000)
  expect(w.calls()).toBe(0)
})
