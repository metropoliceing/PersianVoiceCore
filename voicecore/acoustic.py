"""Small reference baseline for classifying isolated vowels, offline."""
import math
import statistics


def spectrum(samples, rate):
    """Log powers around the most energetic 40 ms of an isolated syllable."""
    width = rate // 25
    if rate < 8000 or len(samples) < width or not all(map(math.isfinite, samples)):
        raise ValueError("expected a finite recording of at least 40 ms at 8 kHz or above")
    def power(start):
        return sum(x*x for x in samples[start:start+width])
    start = max(range(0, len(samples)-width+1, width//2), key=power)
    frame = samples[start:start+width]
    average = statistics.mean(frame)
    frame = [(x-average) * (0.5 - 0.5*math.cos(2*math.pi*i/(width-1)))
             for i, x in enumerate(frame)]
    energy = sum(x*x for x in frame)
    if energy <= 1e-12:
        raise ValueError("silent or constant frame")
    # Goertzel recurrence, grouped into 200 Hz bands.
    features = []
    for low in range(100, 3900, 200):
        band = 0.0
        for frequency in range(low, low+200, 50):
            coefficient = 2 * math.cos(2 * math.pi * frequency / rate)
            prev = older = 0.0
            for x in frame:
                prev, older = x + coefficient * prev - older, prev
            band += prev*prev + older*older - coefficient*prev*older
        features.append(math.log(max(1e-10, band/energy)))
    return features


def fit(examples):
    """Per-label centroids from labeled feature vectors."""
    groups = {}
    for label, vector in examples:
        groups.setdefault(label, []).append(vector)
    if not groups:
        raise ValueError("no training examples")
    return {label: tuple(map(statistics.mean, zip(*vectors, strict=True)))
            for label, vectors in groups.items()}


def predict(centroids, vector):
    return min(centroids, key=lambda label: math.dist(centroids[label], vector))
