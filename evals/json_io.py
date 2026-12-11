import json
import os


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value, *, private=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    opener = (lambda name, flags: os.open(name, flags, 0o600)) if private else None
    with open(path, "x", encoding="utf-8", opener=opener) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
