"""One-time setup for the Parrot.

  python setup_parrot.py --captain-folder <path to your Captain chat's folder>

It:
  1. makes config.json from config.example.json, asking what to call you and your Captain chat's title;
  2. downloads the voice (Kokoro) and wake word (openWakeWord) models into ~/.claude-crew/parrot/models;
  3. links the Parrot to your Captain chat: adds two hooks to <Captain folder>/.claude/settings.json (your other settings
     there are kept), so the Captain hears what the Parrot heard, and the Parrot speaks the Captain's replies;
  4. runs the self-check.
Install the Python packages first: python -m pip install -r requirements.txt"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config  # noqa: E402

KOKORO_URL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
LINK = os.path.join(config.HERE, 'captain_link')


def ask(question, default):
    try:
        got = input(f'{question} [{default}]: ').strip()
    except EOFError:
        got = ''
    return got or default


def make_config(args):
    cfg = config.load()
    if not os.path.exists(config.CONFIG) or args.name or args.captain:
        cfg['user_name'] = args.name if args.name is not None else ask('What should the Parrot call you?', cfg.get('user_name') or 'Captain')
        cfg['captain_title'] = args.captain or ask('Exact title of your Captain chat', cfg.get('captain_title') or 'Captain')
    config.save(cfg)
    print(f'settings saved: {config.CONFIG}')
    return cfg


def download(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        print(f'already here: {os.path.basename(path)}')
        return
    print(f'downloading {os.path.basename(path)} ...', flush=True)
    with urllib.request.urlopen(url, timeout=60) as r, open(path + '.part', 'wb') as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    os.replace(path + '.part', path)


def get_models(cfg):
    from speech import KOKORO_MODEL, KOKORO_VOICES, models_dir
    d = models_dir()
    for name in (KOKORO_MODEL, KOKORO_VOICES):
        download(KOKORO_URL + name, os.path.join(d, name))
    if cfg.get('wake_word'):
        import openwakeword.utils
        try:
            openwakeword.utils.download_models(model_names=[cfg['wake_word']])
        except TypeError:
            openwakeword.utils.download_models()


def hook_command(script):
    return f'"{sys.executable}" "{os.path.join(LINK, script)}"'


def link_captain(folder):
    """Adds the two hooks to <folder>/.claude/settings.json, keeping everything else in it. Safe to run again."""
    folder = os.path.abspath(os.path.expanduser(folder))
    if not os.path.isdir(folder):
        raise SystemExit(f'No such folder: {folder}')
    path = os.path.join(folder, '.claude', 'settings.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    settings = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            settings = json.load(f)
    hooks = settings.setdefault('hooks', {})
    for event, script in (('UserPromptSubmit', 'memory_hook.py'), ('Stop', 'speak_hook.py')):
        cmd = hook_command(script)
        groups = hooks.setdefault(event, [])
        if not any(h.get('command') == cmd for g in groups for h in g.get('hooks', [])):
            groups.append({'hooks': [{'type': 'command', 'command': cmd, 'timeout': 15}]})
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=2)
    print(f'linked to the Captain chat folder: {path}')
    return path


def main():
    ap = argparse.ArgumentParser(description='Set up the Parrot.')
    ap.add_argument('--captain-folder', help="your Captain chat's working folder (to link the two)")
    ap.add_argument('--name', help='what the Parrot calls you')
    ap.add_argument('--captain', help="your Captain chat's exact title")
    ap.add_argument('--skip-models', action='store_true', help="don't download models")
    args = ap.parse_args()
    cfg = make_config(args)
    if not args.skip_models:
        get_models(cfg)
    if args.captain_folder:
        link_captain(args.captain_folder)
        cfg['captain_folder'] = os.path.abspath(os.path.expanduser(args.captain_folder))
        config.save(cfg)
    else:
        print('not linked to a Captain chat yet: run again with --captain-folder <folder> to link it')
    import selfcheck
    sys.exit(selfcheck.main())


if __name__ == '__main__':
    main()
