"""Settings and folders for the Parrot.

Your settings live in parrot/config.json (made from config.example.json by setup_parrot.py). Everything the Parrot writes while it
runs (the shared conversation log, its own state) lives in ~/.claude-crew/parrot/, or in PARROT_HOME if that is set, so the
repo folder itself never holds anything personal."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLE = os.path.join(HERE, 'config.example.json')
CONFIG = os.path.join(HERE, 'config.json')


def data_dir():
    d = os.environ.get('PARROT_HOME') or os.path.join(os.path.expanduser('~'), '.claude-crew', 'parrot')
    os.makedirs(d, exist_ok=True)
    return d


def defaults():
    with open(EXAMPLE, encoding='utf-8') as f:
        return json.load(f)


def load(path=CONFIG):
    """The example settings, with whatever config.json changes on top. Unknown keys in config.json are kept."""
    cfg = defaults()
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            mine = json.load(f)
        if not isinstance(mine, dict):
            raise SystemExit(f'{path} must hold a JSON object')
        cfg.update(mine)
    return cfg


def save(cfg, path=CONFIG):
    with open(path + '.new', 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2)
    os.replace(path + '.new', path)
