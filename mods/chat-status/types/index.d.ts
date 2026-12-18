/** One of your other Claude Code chats, as the band shows it. */
export type Chat = {
  id: string
  title: string
  isRunning: boolean
  /** The app marks it as waiting on you (a question, a plan or card to approve, a permission prompt). */
  needsYou: boolean
  /** Last activity, ms since the epoch. */
  lastAt: number
}

declare module 'claude-code' {
  interface PluginState {
    'chat-status': {
      chats: Chat[]
      /** When the list was last read, ms since the epoch; 0 before the first read. */
      checkedAt: number
      /** Why the last read failed, or '' when it worked. */
      problem: string
    }
  }
}
