"""Checks that every part of the Parrot is in place, and says plainly what isn't.

  python selfcheck.py            everything, including one tiny question to Claude
  python selfcheck.py --offline  skip the Claude question"""
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

PACKAGES = ('numpy', 'sounddevice', 'pynput', 'faster_whisper', 'kokoro_onnx', 'openwakeword')


def checks(offline=False):
    """Yields (ok, what, fix)."""
    yield sys.version_info >= (3, 9), f'Python {sys.version.split()[0]}', 'Use Python 3.9 or newer.'
    yield os.path.exists(config.CONFIG), 'config.json', 'Run python setup_parrot.py.'
    cfg = config.load()
    for p in PACKAGES:
        try:
            importlib.import_module(p)
            yield True, f'package {p}', ''
        except Exception as e:
            yield False, f'package {p} ({type(e).__name__})', 'Run python -m pip install -r requirements.txt.'
    from speech import KOKORO_MODEL, KOKORO_VOICES, models_dir
    for m in (KOKORO_MODEL, KOKORO_VOICES):
        yield os.path.exists(os.path.join(models_dir(), m)), f'voice model {m}', 'Run python setup_parrot.py to download it.'
    try:
        import sounddevice as sd
        sd.check_input_settings(device=cfg.get('mic_device'), samplerate=16000, channels=1, dtype='int16')
        yield True, 'microphone', ''
    except Exception as e:
        yield False, f'microphone ({e})', 'Check mic_device in config.json (null = the default mic).'
    try:
        import sounddevice as sd
        sd.check_output_settings(device=cfg.get('speaker_device'), samplerate=24000, channels=1)
        yield True, 'speaker', ''
    except Exception as e:
        yield False, f'speaker ({e})', 'Check speaker_device in config.json (null = the default speaker).'
    import brain
    try:
        brain.find_claude()
        yield True, 'Claude Code CLI', ''
    except SystemExit as e:
        yield False, 'Claude Code CLI', str(e)
        return
    folder = cfg.get('captain_folder')
    linked = False
    if folder:
        try:
            with open(os.path.join(folder, '.claude', 'settings.json'), encoding='utf-8') as f:
                linked = 'speak_hook.py' in json.dumps(json.load(f))
        except (OSError, ValueError):
            pass
    yield linked, 'link to the Captain chat', 'Run python setup_parrot.py --captain-folder <folder>.'
    if not offline:
        data = brain._run(['-p', '--model', cfg['quick_model'], '--tools', '', '--strict-mcp-config', '--settings', '{"disableAllHooks": true}',
                           '--no-session-persistence', '--output-format', 'json'], 'Reply with the single word: aye',
                          brain._folder('quick'), 60)
        ok = not data.get('is_error') and 'aye' in str(data.get('result', '')).lower()
        yield ok, 'Claude answers', 'Run claude auth login.' if brain.needs_login(data.get('result')) else str(data.get('result'))[:120]


def main():
    offline = '--offline' in sys.argv
    bad = 0
    for ok, what, fix in checks(offline):
        print(('  ok   ' if ok else '  FIX  ') + what + ('' if ok else f'  ->  {fix}'))
        bad += not ok
    print('All hands on deck.' if not bad else f'{bad} thing(s) to fix before the Parrot can fly.')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
