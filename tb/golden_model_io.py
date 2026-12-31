#!/usr/bin/env python3
"""Golden reference vector generator for maf_io (Synchronous I/O Register Interface).

Reproduces all 13 moving-average verification scenarios from the group project's
golden_model.py while emitting both the 10-bit running sum and the truncated
8-bit division-by-four output (floor(sum / 4)) for self-checking maf_io.sv.
"""

from collections import deque
from pathlib import Path
from random import Random


def moving_average_steps(samples):
    """Yield (running_sum_10bit, truncated_avg_8bit) for each input sample."""
    history = deque([0, 0, 0, 0], maxlen=4)
    for sample in samples:
        if not 0 <= sample <= 255:
            raise ValueError("sample must fit in 8 bits")
        history.append(sample)
        total = sum(history)
        yield total, total // 4


def scenario(name, samples):
    yield f"scenario 0 0 0 {name}"
    yield "reset 0 0 0 -"
    values = [sample for sample in samples if sample is not None]
    expected = iter(moving_average_steps(values))
    for sample in samples:
        if sample is None:
            yield "idle 5 0 0 -"
        else:
            exp_sum, exp_out = next(expected)
            yield f"sample {sample} {exp_sum} {exp_out} -"
    yield "idle 5 0 0 -"


def generate_vectors():
    rng = Random(0xA5D16)
    scenarios = {
        "reset_warm_start": [4, 8, 12, 16, 20],
        "constant_zero": [0] * 8,
        "constant_max": [255] * 8,
        "step": [0] * 4 + [200] * 5 + [0] * 5,
        "impulse": [0, 0, 255, 0, 0, 0, 0, 0],
        "alternating": [0, 255] * 6,
        "arithmetic_boundaries": [0, 1, 254, 255, 255, 255, 255, 255, 254, 1, 0],
        "random_seed_A5D16": [rng.randrange(256) for _ in range(512)],
        "back_to_back": [13, 27, 94, 23, 155, 91, 0, 6],
        "idle_gaps": [None, 21, None, 90, None, 0, None, 255, None, 72, None],
    }

    for name, samples in scenarios.items():
        yield from scenario(name, samples)

    for wait_cycles, state in enumerate(("SUB_OLD", "ADD_NEW", "OUTPUT")):
        yield f"scenario 0 0 0 reset_in_{state}"
        yield "reset 0 0 0 -"
        first_sum, first_out = next(moving_average_steps([255]))
        yield f"sample 255 {first_sum} {first_out} -"
        yield f"idle {wait_cycles} 0 0 -"
        yield "reset 0 0 0 -"
        for sample, (exp_sum, exp_out) in zip([20, 60], moving_average_steps([20, 60])):
            yield f"sample {sample} {exp_sum} {exp_out} -"
        yield "idle 5 0 0 -"


if __name__ == "__main__":
    vectors = Path(__file__).with_name("test_vectors_io.txt")
    vectors.write_text("\n".join(generate_vectors()) + "\n", encoding="ascii")
