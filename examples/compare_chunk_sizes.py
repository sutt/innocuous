"""Replay the same short message using two recorded chunk sizes.

Run from a checkout with the project dependencies installed:
    python -m examples.compare_chunk_sizes

This demonstration uses the two existing, real recorded logit files. It does
not download model weights or claim that the result generalizes to new prompts.
"""
import logging
from pathlib import Path
from unittest.mock import patch

from stego_llm import main_decode, main_encode
from stego_llm.core import decoder
from stego_llm.llm.mock import (
    MockLlama,
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)

ROOT = Path(__file__).resolve().parents[1]
PROMPT = "Below is an iambic penatameter poem. Complete it:\nThe king"
MESSAGE = b"hello world"
CASES = {2: "the-king-1.log", 3: "the-king-2.log"}


def compare_case(chunk_size: int) -> tuple[str, bytes, int]:
    """Return the carrier, recovered bytes, and decoder dead-end count."""
    log = ROOT / "tests" / "data" / "recorded-logits" / CASES[chunk_size]
    replay = create_mock_get_token_probabilities(3, str(log))
    with (
        patch("stego_llm.core.encoder.create_llm_client", mock_create_llm_client),
        patch("stego_llm.core.encoder.get_token_probabilities", replay),
    ):
        carrier = main_encode(PROMPT, MESSAGE, chunk_size=chunk_size)

    # The fixture is the original successful token path. The library's
    # existing replay tests rewind the mock counter when the decoder explores
    # a dead end; keep this explicit rather than pretending it is live inference.
    client = MockLlama()
    backtracks = 0
    trace = decoder._trace_decoding_step

    def on_trace(step: str, **kwargs):
        nonlocal backtracks
        if step == "branch_deadend":
            backtracks += 1
            client.counter -= 1
        return trace(step, **kwargs)

    replay = create_mock_get_token_probabilities(3, str(log))
    with (
        patch("stego_llm.core.decoder.create_llm_client", return_value=client),
        patch("stego_llm.core.decoder.get_token_probabilities", replay),
        patch("stego_llm.core.decoder._trace_decoding_step", on_trace),
    ):
        decoded = main_decode(carrier, PROMPT, chunk_size=chunk_size)

    if decoded != MESSAGE:
        raise RuntimeError(f"Fixture {log.name}: roundtrip mismatch")
    return carrier, decoded, backtracks


def main() -> None:
    print("Recorded comparison (not a live model benchmark)")
    previous_disable = logging.root.manager.disable
    try:
        # The library enables detailed tracing. Keep the example output concise.
        logging.disable(logging.CRITICAL)
        results = [(size, compare_case(size)) for size in CASES]
    finally:
        logging.disable(previous_disable)
    for chunk_size, (carrier, decoded, backtracks) in results:
        print(f"\nChunk size {chunk_size} ({CASES[chunk_size]})")
        print(carrier)
        print(f"Recovered: {decoded!r}")
        print(f"Carrier suffix: {len(carrier) - len(PROMPT)} characters")
        print(f"Decoder dead ends encountered: {backtracks}")


if __name__ == "__main__":
    main()
