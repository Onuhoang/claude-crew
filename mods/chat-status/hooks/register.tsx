// Chat status band: a few lines above the prompt, in every chat, showing which of your other chats are
//   ⚠ waiting on you (a question, a plan or card to approve, a permission prompt),
//   ● working right now,
//   ✓ finished in the last 30 minutes.
// With 20+ chats you no longer click through the sidebar to find the one that needs you.
//
// It reads the desktop app's own session list (the same state the sidebar shows) every 20 s, so it can't go stale the way
// status files written by each chat do. With nothing to show it draws nothing.
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Chat } from '../types'

const POLL_MS = 20_000
const RECENT_MS = 30 * 60_000 // "just finished" = idle, with activity in the last 30 minutes
const MAX_RECENT = 4

// Change the shape tag when Chat's fields change: it declines what an older version stored.
const chats = atom({ plugin: 'chat-status', key: 'chats' } as const, [], { shape: 'chats-1' })
const checkedAt = atom({ plugin: 'chat-status', key: 'checkedAt' } as const, 0)
const problem = atom({ plugin: 'chat-status', key: 'problem' } as const, '')

type Row = {
  sessionId?: string
  title?: string
  isArchived?: boolean
  isRunning?: boolean
  /** The sidebar row's mark: "needs_input" while a question or an approval waits on you. */
  state?: string
  lastActivityAt?: string
}

const SERVER = 'ccd_session_mgmt'

/** Reads the session list; true when it worked. */
async function poll($: EngineInterface): Promise<boolean> {
  try {
    const r = await $.mcp.call(SERVER, 'list_sessions', { limit: 40 })
    const text = r.content.find(b => b.type === 'text')?.text ?? ''
    if (r.isError) throw new Error(text.slice(0, 120) || 'the session list said no')
    const rows: Row[] = JSON.parse(text)
    const list: Chat[] = rows
      .filter(s => !s.isArchived && s.sessionId)
      .map(s => ({
        id: String(s.sessionId),
        title: String(s.title || 'Untitled chat'),
        isRunning: !!s.isRunning,
        needsYou: s.state === 'needs_input',
        lastAt: Date.parse(s.lastActivityAt ?? '') || 0,
      }))
    await update($, chats, () => list)
    await update($, checkedAt, async () => $.clock.now())
    await update($, problem, () => '')
    return true
  } catch (err) {
    const why = err instanceof Error ? err.message : String(err)
    await update($, problem, () => why.slice(0, 140))
    return false
  }
}

// A fresh chat can start before the desktop app has connected its session tools. So: ask the app to connect them, and
// keep retrying with a growing wait instead of giving up after the first try.
const R = { live: false, tries: 0 }

async function connectAndPoll($: EngineInterface): Promise<boolean> {
  if (await poll($)) return true
  try {
    await $.mcp.connect(SERVER)
  } catch {
    // not connectable yet
  }
  return poll($)
}

function startPolling($: EngineInterface): void {
  if (R.live) return
  R.live = true
  $.clock.every(POLL_MS, () => {
    void poll($)
  })
}

/** 3 s, 6 s, 12 s ... up to 60 s; ten tries (about five minutes), then only when a turn ends. */
function retry($: EngineInterface): void {
  if (R.live || R.tries >= 10) return
  const wait = Math.min(60_000, 3_000 * 2 ** Math.min(R.tries, 5))
  R.tries += 1
  $.clock.after(wait, () => {
    void connectAndPoll($).then(ok => (ok ? startPolling($) : retry($)))
  })
}

async function begin($: EngineInterface): Promise<void> {
  // Headless runs (claude -p from a script) have no app to ask, and nothing may hold them open.
  if (await $.env.get('HEADMASTER_HEADLESS')) return
  if (await connectAndPoll($)) startPolling($)
  else retry($)
}

function ago(ms: number): string {
  const m = Math.max(0, Math.round(ms / 60_000))
  return m < 1 ? 'just now' : `${m}m ago`
}

/** Chats that can't go on without you, longest-waiting first. */
export function waiting(list: Chat[]): string[] {
  return list
    .filter(c => c.needsYou)
    .sort((a, b) => a.lastAt - b.lastAt)
    .map(c => c.title)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    void begin($)
    return next(e)
  })

  // A turn of this chat ending is a good moment to refresh too, or to try again if it never connected.
  on('turn.complete', async ($, e, next) => {
    if (R.live) void poll($)
    else void connectAndPoll($).then(ok => ok && startPolling($))
    return next(e)
  })

  // With nothing to say the band passes, and the app would draw that pass as an empty bar. So this plugin's pass-through
  // row is left out of the band, unless a survey is using it.
  on('ui.render', { component: 'AbovePromptList' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)
    const rows = e.props.rows.filter(r => !(r.plugin === 'chat-status' && (r.tree as { type?: string }).type === 'engine'))
    return rows.length === e.props.rows.length ? next(e) : next({ ...e, props: { ...e.props, rows } })
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props.hasSurvey) return next(e)

    const [list, seen] = await Promise.all([read($, chats), read($, checkedAt)])
    const { Box, Text } = $.ui.resolve(e)

    // Until the first read works the band stays out of the way: no error line while it keeps retrying.
    if (seen === 0) return next(e)

    const now = await $.clock.now()
    const needs = waiting(list)
    const working = list.filter(c => c.isRunning && !c.needsYou).sort((a, b) => b.lastAt - a.lastAt)
    const recent = list
      .filter(c => !c.isRunning && !c.needsYou && now - c.lastAt < RECENT_MS)
      .sort((a, b) => b.lastAt - a.lastAt)
      .slice(0, MAX_RECENT)
    if (!needs.length && !working.length && !recent.length) return next(e)

    return (
      <Box flexDirection="column">
        {needs.length > 0 && (
          <Text wrap="truncate-end">
            <Text bold color="warning">
              {`⚠ ${needs.length} ${needs.length === 1 ? 'needs' : 'need'} you: `}
            </Text>
            <Text>{needs.join('  ·  ')}</Text>
          </Text>
        )}
        {working.length > 0 && (
          <Text wrap="truncate-end">
            <Text bold color="success">
              {`● ${working.length} working: `}
            </Text>
            <Text>{working.map(c => c.title).join('  ·  ')}</Text>
          </Text>
        )}
        {recent.length > 0 && (
          <Text dimColor wrap="truncate-end">
            {'✓ Finished: '}
            {recent.map(c => `${c.title} (${ago(now - c.lastAt)})`).join('  ·  ')}
          </Text>
        )}
      </Box>
    )
  })
}
