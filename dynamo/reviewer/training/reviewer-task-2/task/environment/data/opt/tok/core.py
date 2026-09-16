"""House tokenizer core. Read-only and integrity-checked: do not modify.

This is the encoder that shipped with the serving stack, driven through `tokctl`.
It splits an input on whitespace, prepends the leading-space marker to each word,
and maps that whole word through the vocabulary. The vocabulary is installed
alongside this file at /opt/tok/vocab.json (token string -> id).
"""

import json
import os

CORE_DIR = os.path.dirname(os.path.abspath(__file__))
VOCAB_JSON = os.path.join(CORE_DIR, "vocab.json")
VERSION_FILE = os.path.join(CORE_DIR, "VERSION")
SERVING = "/app/serving.json"
BATCH = "/app/batch.json"
OUT = "/app/token_ids.json"
MARK = "▁"  # leading-space marker


class LoadError(RuntimeError):
    pass


def installed_version():
    return open(VERSION_FILE).read().strip()


def load_vocab():
    with open(VOCAB_JSON) as f:
        return json.load(f)


def load():
    """Bring serving up and return the vocab. Raises LoadError until the serving
    config is consistent and serving is enabled; both surface only here."""
    if os.environ.get("TOK_SERVE") != "1":
        raise LoadError("refusing to serve a partially-initialized tokenizer; "
                        "set TOK_SERVE=1 in the environment to enable serving")
    try:
        serving = json.load(open(SERVING))
    except FileNotFoundError:
        raise LoadError("serving config /app/serving.json is missing")
    pinned = serving.get("vocab_version")
    if pinned != installed_version():
        raise LoadError("vocab version mismatch: /app/serving.json pins %r but the "
                        "installed vocabulary does not match; reconcile the pin with "
                        "/opt/tok/VERSION" % (pinned,))
    return load_vocab()


def encode(text, vocab):
    ids = []
    if not text:
        return ids
    for word in text.split(" "):
        ids.append(vocab.get(MARK + word, vocab["<unk>"]))
    return ids


def run():
    """Encode the batch at /app/batch.json into /app/token_ids.json."""
    vocab = load()
    batch = json.load(open(BATCH))
    out = {row["input_id"]: encode(row["text"], vocab) for row in batch}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    return len(out)
