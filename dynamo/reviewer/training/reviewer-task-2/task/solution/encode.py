"""Reference encoding for the house tokenizer.

The shipped core is the naive encoder and emits wrong ids, so this reimplements
the encoding from the installed vocabulary at /opt/tok/vocab.json. It composes
the steps the naive path skips: normalize to NFC, segment each word greedily
(longest match first) with a per-word marker fallback, and wrap the flagged
inputs with the begin/end pair.
"""

import json
import unicodedata

VOCAB_JSON = "/opt/tok/vocab.json"
BATCH = "/app/batch.json"
OUT = "/app/token_ids.json"
MARK = "▁"  # leading-space marker on word-initial pieces


def segment_word(word, vocab):
    ids = []
    i, n, first = 0, len(word), True
    while i < n:
        hit = None
        for j in range(n, i, -1):
            sub = word[i:j]
            if first and (MARK + sub) in vocab:
                hit = (vocab[MARK + sub], j)
                break
            if sub in vocab:
                hit = (vocab[sub], j)
                break
        if hit is None:
            ids.append(vocab["<unk>"])
            i += 1
            first = False
            continue
        ids.append(hit[0])
        i = hit[1]
        first = False
    return ids


def encode(text, add_special, vocab):
    t = unicodedata.normalize("NFC", text)
    ids = []
    if add_special:
        ids.append(vocab["<s>"])
    if t:
        for word in t.split(" "):
            ids.extend(segment_word(word, vocab))
    if add_special:
        ids.append(vocab["</s>"])
    return ids


def main():
    with open(VOCAB_JSON) as f:
        vocab = json.load(f)
    batch = json.load(open(BATCH))
    out = {row["input_id"]: encode(row["text"], row["add_special"], vocab)
           for row in batch}
    with open(OUT, "w") as f:
        json.dump(out, f, indent=2)
    print("wrote %d encoded inputs to %s" % (len(out), OUT))


if __name__ == "__main__":
    main()
