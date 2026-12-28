# Roadmap

| Item | Status |
| --- | --- |
| Lexicon schema and verified public releases | **Partial.** The sister repository validates its records. Its 1,681 pending entries are excluded from approved context. Expert review and a release manifest are pending. |
| Nava Q8 adapter and audio comparison | **Partial.** The offline adapter, silence and low-level steady-noise guard, and local benchmark work with the installed Parsyar-Voice wrapper. Mixed Persian-English audio and contractor commands remain to be tested. The installed wrapper has no context argument. |
| TTS, translation, and review of an existing language app | **Not started.** The protocols exist. Implementation and app review are pending. |
| Streaming, VAD, SIP, and Windows/Linux/Android SDKs | **Not started.** The guard works on whole clips. |
| Speech metrics | **Partial.** Local WER, CER without spaces, numeric integrity, and latency are implemented. The optional spoken-number hook was exercised with a fake and the real local parser. Terminology recall, peak memory, and a larger numeric evaluation are pending. |
| Production readiness | **Partial.** Local tests and a pilot with real Persian audio are complete. Platform, security, and representative command tests are pending. |

## Run the offline benchmark

Use PCM WAV files (16 kHz, mono, 16-bit for Nava) and a UTF-8 TSV with the
header `file<TAB>reference`. Use paths relative to the WAV folder. Leave the
reference cell empty for silence or noise controls.

```powershell
$env:VOICECORE_NAVA_ENGINE = 'D:\Claude\Parsyar-Voice\Source\engine.py'
$env:VOICECORE_NAVA_MODEL = 'D:\Claude\Parsyar-Voice\Models\ggml-nava-q8_0.bin'
.\.venv\Scripts\python.exe -B -m voicecore.benchmark .venv/nava-benchmark/wav .venv/nava-benchmark/references.tsv --digits-parser 'D:\Claude\Engines\text\spoken-numbers'
```

For another adapter, pass `--adapter package.module:Factory`. The callable
creates an ASR adapter and may receive a JSON object via `--adapter-kwargs`.
For Nava, constructor options include `engine_path`, `model_path`, `gpu`
and `guard`. The default is GPU with the guard enabled. The installed wrapper
uses the local Handy DLL or the directory in `PARSYAR_VOICE_LIB`.

The optional digits directory contains trusted `textnorm.py` and
`numbers_fa.py`. It can also be set with `VOICECORE_DIGITS_PARSER`.
`--no-digits` disables the hook. With the hook enabled, one ASR pass supplies
both sets of scores. WER and CER divide total edits by total reference words
and characters. Text scoring normalizes Persian letters and digit scripts,
ignores case and punctuation, and excludes spaces from CER. The number check
compares written digit sequences in order, preserving signs, leading zeros and
separator spelling after the existing digit normalization. Its denominator is
the number of clips with digits in their references. Clips that acquire digits
despite having none in the reference are counted separately. Time is wall time
per clip, including WAV reading, the guard and conversion when enabled. Model
loading is excluded.

## Local results, 2026-12-28

Nava Q8 ran on the RX 6700M using the 27 complete Persian FLEURS development
clips recovered from the local archive. FLEURS files are 32-bit float WAV; each
sample was scaled by 32767, rounded and clipped to 16-bit PCM. References use
the original text column of the local FLEURS TSV. The guard was enabled.

| Metric | Raw Nava | All spoken numbers | Only 10 and above |
| --- | ---: | ---: | ---: |
| Word error rate | 11.70% (77/658) | 10.94% (72/658) | 10.94% (72/658) |
| Character error rate without spaces | 3.23% (83/2,572) | 2.29% (59/2,572) | 2.29% (59/2,572) |
| Exact digit sequences on numeric-reference clips | 0/3 | 2/3 | 1/3 |
| Clips with digits only in the output | 0 | 3 | 2 |

One clip took about 1.2 seconds. Use `--digits-minimum 10` for commands: it
keeps phrases such as «هر دو» as words. Three clips with numbers are far too few
to claim a number accuracy.

A first run reported 36.32% WER. That was a data error, not the model: the float
samples had been read as 32-bit integers, which distorted the audio. An earlier
independent run on the same clips measured 11.3% with a slightly different text
normalization, so the baseline is reproduced.

On three synthetic controls (two seconds each of silence, low steady noise and
a low steady tone), the model produced text in 3/3 clips with the guard disabled
and 0/3 with it enabled. The quiet-speech rejection rate remains to be measured
on real recordings. Local reports are under `.venv/nava-benchmark`.
