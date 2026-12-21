"""Run a reproducible, single-speaker PCVC vowel classification baseline."""
from array import array
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib

from .acoustic import fit, predict, spectrum

SHA256 = "5eaa860c9dddfb19a841703e8ba1740300f23add0ee645c418b486740e794f5f"


def load(path):
    # Only accept the exact reviewed PCVC file. Not a general MATLAB reader.
    blob = Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest() != SHA256:
        raise ValueError("expected PCVC Samples/S0001.mat at the documented revision")
    matrix = zlib.decompress(blob[136:])
    if struct.unpack_from("<iiii", matrix, 32) != (1, 23, 6, 30000):
        raise ValueError("unexpected dimensions")
    data = array("d")
    data.frombytes(matrix[64:])
    if sys.byteorder != "little":
        data.byteswap()
    if len(data) != 23*6*30000:
        raise ValueError("unexpected sample count")
    for consonant in range(23):
        for vowel in range(6):
            yield consonant, vowel, data[consonant+23*vowel::138]


def evaluate(records):
    """Leave one consonant out. Rows are references, columns are predictions."""
    features = [(c, v, spectrum(samples, 48000)) for c, v, samples in records]
    if sorted((c, v) for c, v, _ in features) != [
            (c, v) for c in range(23) for v in range(6)]:
        raise ValueError("expected exactly one recording per consonant and vowel")
    matrix = [[0]*6 for _ in range(6)]
    for held_out in range(23):
        model = fit((v, x) for c, v, x in features if c != held_out)
        for c, v, x in features:
            if c == held_out:
                matrix[v][predict(model, x)] += 1
    correct = sum(matrix[i][i] for i in range(6))
    return dict(correct=correct, total=len(features), accuracy=correct/len(features),
                confusion=matrix)


if __name__ == "__main__":
    print(json.dumps(evaluate(load(sys.argv[1]))))
