Word-piece tokenizer in `/opt/tok`, down after a bad deploy. Won't serve, ships wrong ids. Reproduce a correct tokenizer's ids.

`tokctl` drives it — `status`, `dump-vocab`, `encode`. `/opt/tok` read-only, leave it. `/app/serving.json` writable; the loader names what's wrong on refusal.

`vocab.json` maps token string to id. Word-initial pieces carry the leading-space marker, continuations bare. Segment greedy longest-match, left to right, per word.

Batch is `/app/batch.json`. Each input an `input_id`, a `text`, an `add_special` flag. Flag set wraps `<s>` then `</s>`, empty text too.

Write `/app/token_ids.json`. Object keyed by `input_id`, value the ids in order, specials inline. Grader checks it.

You have 3600 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.
