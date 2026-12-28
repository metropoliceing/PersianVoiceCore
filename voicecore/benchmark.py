"""Benchmark a local ASR adapter on WAV files and a UTF-8 reference TSV."""

import argparse
from contextlib import contextmanager, redirect_stdout
import csv
from importlib import import_module
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from .interfaces import ASR
from .metrics import _numbers
from .sentences import aggregate, errors


def read_references(folder, references):
    root = Path(folder).resolve()
    clips = {}
    with Path(references).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t", strict=True)
        if next(rows, []) != ["file", "reference"]:
            raise ValueError("TSV header must be file<TAB>reference")
        for row in rows:
            if len(row) != 2 or not row[0].strip():
                raise ValueError(f"expected a WAV filename and reference on TSV line {rows.line_num}")
            name, reference = row
            relative = Path(name)
            audio = (root / relative).resolve()
            if relative.anchor or not audio.is_relative_to(root) or audio.suffix.lower() != ".wav":
                raise ValueError(f"expected a relative WAV path under the audio folder: {name}")
            if audio in clips:
                raise ValueError(f"duplicate WAV path: {name}")
            if not audio.is_file():
                raise FileNotFoundError(audio)
            clips[audio] = (name, reference)
    if not clips:
        raise ValueError("TSV has no audio rows")
    return clips


def _score_clip(reference, transcript, seconds):
    ref_numbers, hyp_numbers = _numbers(reference), _numbers(transcript)
    return dict(
        errors(reference, transcript),
        transcript=transcript,
        seconds=seconds,
        has_reference_numbers=bool(ref_numbers),
        has_output_numbers=bool(hyp_numbers),
        numbers_match=ref_numbers == hyp_numbers,
    )


def _summarize(rows):
    # Keep the denominator fixed between modes and count unexpected digits separately.
    numeric = [row for row in rows if row["has_reference_numbers"]]
    matches = sum(row["numbers_match"] for row in numeric)
    return dict(
        aggregate(rows),
        seconds_per_clip=sum(row["seconds"] for row in rows) / len(rows),
        numeric_reference_clips=len(numeric),
        numeric_exact_matches=matches,
        number_integrity=matches / len(numeric) if numeric else None,
        unexpected_number_clips=sum(
            row["has_output_numbers"] and not row["has_reference_numbers"] for row in rows
        ),
    )


def benchmark(adapter: ASR, clips, *, language="fa", context="", normalize_digits=None):
    results = []
    for path, (name, reference) in clips.items():
        start = perf_counter()
        transcript = adapter.transcribe(path, language=language, context=context)
        seconds = perf_counter() - start
        result = {"file": name, "reference": reference,
                  "raw": _score_clip(reference, transcript, seconds)}
        if normalize_digits is not None:
            start = perf_counter()
            converted = normalize_digits(transcript)
            converted_seconds = seconds + (perf_counter() - start)
            result["with_digits"] = _score_clip(reference, converted, converted_seconds)
        results.append(result)
    summaries = {"raw": _summarize([row["raw"] for row in results])}
    if normalize_digits is not None:
        summaries["with_digits"] = _summarize([row["with_digits"] for row in results])
    return {"summary": summaries, "results": results}


@contextmanager
def _adapter_logs_to_stderr():
    # The native Nava library can print directly to file descriptor 1.
    sys.stdout.flush()
    saved = os.dup(1)
    try:
        os.dup2(2, 1)
        with redirect_stdout(sys.stderr):
            yield
    finally:
        os.dup2(saved, 1)
        os.close(saved)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_folder", type=Path)
    parser.add_argument("references", type=Path)
    parser.add_argument("--adapter", default="voicecore.nava:NavaASR", metavar="MODULE:FACTORY")
    parser.add_argument("--adapter-kwargs", type=json.loads, default="{}", metavar="JSON_OBJECT")
    parser.add_argument("--language", default="fa")
    parser.add_argument("--context", default="")
    digits = parser.add_mutually_exclusive_group()
    digits.add_argument("--digits-parser", type=Path, help="directory with the optional local parser")
    parser.add_argument("--digits-minimum", type=float, help="leave smaller spoken numbers as words")
    digits.add_argument("--no-digits", action="store_true", help="ignore VOICECORE_DIGITS_PARSER")
    args = parser.parse_args(argv)
    module, _, factory = args.adapter.partition(":")
    if not module or not factory or not isinstance(args.adapter_kwargs, dict):
        parser.error("use MODULE:FACTORY and a JSON object for adapter arguments")
    clips = read_references(args.audio_folder, args.references)
    with _adapter_logs_to_stderr():
        normalizer = None
        if not args.no_digits and (args.digits_parser or os.environ.get("VOICECORE_DIGITS_PARSER")):
            from .digits import SpokenDigits

            normalizer = SpokenDigits(args.digits_parser, minimum=args.digits_minimum)
        adapter = getattr(import_module(module), factory)(**args.adapter_kwargs)
        try:
            report = benchmark(
                adapter, clips, language=args.language, context=args.context,
                normalize_digits=normalizer,
            )
        finally:
            close = getattr(adapter, "close", None)
            if close is not None:
                close()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
