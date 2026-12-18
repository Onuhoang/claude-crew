# The Parrot 🦜

**A voice companion that sits on your shoulder and talks to your Claude Crew.** Say "Hey Jarvis" (or hold F9), ask
anything, and it answers out loud. Quick questions get an answer in about a second; anything that needs tools goes to its
full half, which can hand the job to your Captain chat. When the Captain finishes, the Parrot reads you the gist.

It is one Parrot with three halves that share one memory:

```
                 you (voice)
                     |
          wake word / hold F9, speech-to-text (local)
                     |
   +-----------------v-----------------+
   |  quick half: small fast model,    |---- answers right away, out loud
   |  no tools, always warm            |
   +-----------------+-----------------+
                     | "ESCALATE: On it."
   +-----------------v-----------------+
   |  full half: Claude Code with a    |---- answers out loud
   |  few tools (web, read files)      |
   +-----------------+-----------------+
                     | ListAgents + SendMessage
   +-----------------v-----------------+
   |  your Captain chat (Claude Code   |---- its replies are spoken (speak hook)
   |  desktop), linked by two hooks    |
   +-----------------------------------+

   one shared log (~/.claude-crew/parrot/conversation.md): every half reads it, so what you told one, the others know
```

## What it can do, what it can't, what isn't included

**Can**
- Answer questions, explain things, chat, out loud, with a natural voice (Kokoro).
- Look things up live (web search, web pages) and read files on your computer, through its full half.
- Hand a job to your Captain chat ("tell the Captain to render the demo video"), which does it with your full crew.
- Read you the gist of every Captain-chat reply, so you can work away from the screen.
- Remember the conversation across all three halves and across restarts.

**Can't (by design)**
- Send, post, pay, buy or delete anything itself. Those always go to the Captain chat, which asks you first.
- Edit files, run commands or use your accounts itself. The full half has a short, read-only tool list
  (`full_allowed_tools` in the config); everything else goes to the Captain.
- Hear you while it is thinking or talking: one request at a time. Press the talk key to stop it mid-sentence.

**Not included in this version**
- Echo cancelling and talking over it by voice: the wake word is simply ignored while it speaks. Use headphones if your
  speakers are loud.
- A settings window, a tray icon or an on-screen indicator: settings live in `config.json`, and it runs in a terminal.
- A Mac or Linux build tested on a real machine. It's written to be cross-platform but has only been tested on Windows 11.

## Requirements

- Windows 10/11 (tested). macOS/Linux: untested; on a Mac, the terminal needs Microphone, Input Monitoring and
  Accessibility permissions for the hotkey.
- Python 3.9+ and a microphone and speakers (or a headset).
- [Claude Code](https://code.claude.com) installed and signed in (`claude auth login`): the Parrot uses your own Claude login.
- For the Captain link: the Claude desktop app with your Claude Crew running (see the main [README](../README.md)).
- About 1 GB of disk for the voice, speech-to-text and wake word models (downloaded by setup, not stored in this repo).

## Install

```
cd parrot
python -m pip install -r requirements.txt
python setup_parrot.py --captain-folder "<your Captain chat's folder>"
python parrot.py
```

`setup_parrot.py` asks what to call you and your Captain chat's exact title, downloads the models, adds two hooks to
`<Captain folder>/.claude/settings.json` (keeping your other settings), and runs the self-check. When everything is in
place it prints **All hands on deck.** Start a new Captain chat (or restart it) so it picks up the hooks.

Run the self-check any time: `python selfcheck.py` (or `--offline` to skip the one tiny question it asks Claude).

## Talking to it

- **Wake word:** say "Hey Jarvis", then your request. It stops listening after you pause (`silence_seconds`).
- **Talk key:** hold F9, speak, let go. Pressing it while the Parrot talks stops it.
- The wake word is openWakeWord's free, offline `hey_jarvis` model. Any other openWakeWord model name works in
  `wake_word`; set it to `""` to use only the talk key.

## Settings (`config.json`)

| Key | Default | What it does |
|---|---|---|
| `name` | `Parrot` | what it calls itself |
| `user_name` | (asked at setup) | what it calls you |
| `captain_title` | `Captain` | your Captain chat's exact title, used to hand jobs over |
| `wake_word`, `wake_threshold` | `hey_jarvis`, `0.5` | wake word model and how sure it must be |
| `hotkey` | `f9` | hold-to-talk key (`f9`, `scroll_lock`, a single letter...) |
| `mic_device`, `speaker_device` | `null` | sounddevice device name or number; `null` = system default |
| `silence_seconds`, `max_record_seconds` | `1.2`, `30` | when a spoken request ends |
| `whisper_model`, `whisper_device` | `small.en`, `cpu` | speech-to-text model; `cuda` if you have an NVIDIA GPU |
| `voice`, `voice_speed` | `bm_george`, `1.0` | any Kokoro voice (`af_heart`, `am_michael`, `bf_emma`, ...) |
| `quick_model`, `full_model` | `haiku`, `sonnet` | the Claude models for each half |
| `full_allowed_tools` | web + read-only + ListAgents/SendMessage | the only tools the full half may use |
| `speak_captain_replies` | `true` | read the gist of Captain-chat replies aloud |
| `port` | `8765` | local port the speak hook uses (this computer only) |

## Privacy

- Listening, the wake word, speech-to-text and the voice all run **on your computer**. Audio is never saved or uploaded.
- What you say (as text) goes to Claude through your own Claude Code login, the same as typing it into Claude Code.
- The conversation log stays in `~/.claude-crew/parrot/` (or `PARROT_HOME`). Delete it any time to start fresh.
- The local speak port listens on 127.0.0.1 only and refuses requests from web pages.

## Files

```
parrot.py            the main loop: listen, transcribe, answer, speak
brain.py             the quick and full halves, and spoken summaries (Claude Code CLI)
prompts.py           personality and the one list of abilities both halves use
memory.py            the shared conversation log
speech.py            ears (faster-whisper) and voice (Kokoro)
listen.py            microphone, wake word, talk key, end-of-speech detection
captain_link/        the two Captain-chat hooks (shared memory in, spoken replies out)
setup_parrot.py      one-time setup and linking
selfcheck.py         says what's missing, if anything
tests/               python -m unittest discover parrot/tests (no mic, speaker or Claude needed)
```

## Where to look when something's off

- `~/.claude-crew/parrot/parrot.log`: everything it heard and said, and any errors.
- `~/.claude-crew/parrot/conversation.md`: the shared memory.
- `python selfcheck.py`: what's missing.

## Credits and licenses

The Parrot's code is MIT, like the rest of this repo. It downloads and uses, under their own licenses:
[faster-whisper](https://github.com/SYSTRAN/faster-whisper) (MIT),
[Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (kokoro-onnx: MIT; Kokoro-82M model: Apache 2.0) and
[openWakeWord](https://github.com/dscripka/openWakeWord) (code: Apache 2.0; its pre-trained wake word models, including
`hey_jarvis`, are CC BY-NC-SA 4.0, non-commercial). If you use the Parrot commercially, train or pick a wake word model
you're licensed to use, or use the talk key only.
