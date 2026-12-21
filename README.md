# PersianVoiceCore
هسته متن‌باز گفتار فارسی برای نرم‌افزارها، ربات‌ها و مراکز تماس.
Open Persian speech infrastructure for offline and connected applications.
## Status
Early development. ASR/TTS/translation adapters and acoustic benchmarks are planned, not production-ready.
## Architecture
Model-independent ASR and TTS adapters; contextual lexicon retrieval; safe text normalization; local APIs; streaming; optional translation. Never execute financial or industrial commands without application-level authorization and confirmation.
Lexicon: https://github.com/metropoliceing/PersianLexicon
See [CONTRIBUTING](CONTRIBUTING.md).

## Offline transcript evaluation

Run `python -m unittest discover -s tests -v` from the repository root.
Use `from voicecore.metrics import score` and call
`score("کد ۰۰۷", "کد 007")` for one reference and one candidate.
WER and CER divide edit counts by reference words and Unicode code points
(including spaces), respectively. Empty references raise ValueError.
The comparison uses NFC, Persian kaf and yeh, splits on ZWNJ and collapses
whitespace. Case, punctuation and digit scripts count towards text errors.

The separate numbers_match flag compares ordered digit strings, converting
decimal digits, Arabic decimal/group separators and Unicode minus to ASCII.
It preserves leading zeros and signs. It does not interpret spoken numbers,
units or semantic equivalence. Equal digit strings alone cannot authorize an action.

The 16 original synthetic pairs in tests/fixtures/transcripts.json contain
[reference, candidate, expected numbers_match, word edits, reference word count].
These test scoring logic only. No audio or speech model was evaluated.

## Persian acoustic baseline

See [PCVC evaluation](docs/pcvc-fa.md) for a single-speaker, six-class vowel
experiment on 138 recorded syllables. This is not continuous speech recognition.
