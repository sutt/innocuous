"""
Coded-message example (issue #1) — runs with NO model download.

Encodes a short message into a carrier text with a deterministic mock LLM
standing in for a real llama.cpp model, then decodes it back and verifies the
round-trip. The encode/decode mechanics are identical to the real-model path
in `basic_demo.py`; only the token probabilities come from this mock instead of
a downloaded model. The library's built-in mock tokens (e.g. " a1") are rejected
by the production pre-selection filter (alpha-only tokens), so this example uses
a small English-word vocabulary mock that passes the real filters unchanged.

Run:  python examples/coded_message_example.py
"""

# `stego_llm.llm.interface` imports llama_cpp at module load. This example uses the
# mock LLM instead of a real model, so provide a minimal stub when llama_cpp is not
# installed; the stub is never called on the mock path. Real-model usage (basic_demo)
# still requires installing llama-cpp-python.
import sys
import types

if "llama_cpp" not in sys.modules:
    try:
        import llama_cpp  # noqa: F401  (real dependency present: use it)
    except ImportError:
        _stub = types.ModuleType("llama_cpp")

        class _StubLlama:  # placeholder satisfying the import only
            def __init__(self, *args, **kwargs):
                raise RuntimeError("llama_cpp not installed; this example uses the mock LLM")

        _stub.Llama = _StubLlama
        _stub.llama_log_set = lambda *args, **kwargs: None

        def _stub_getattr(name):  # any other llama_cpp names imported at load time
            def _dummy(*args, **kwargs):
                raise RuntimeError("llama_cpp not installed; this example uses the mock LLM")

            return _dummy

        _stub.__getattr__ = _stub_getattr
        sys.modules["llama_cpp"] = _stub

import numpy as np
import stego_llm.core.decoder as decoder_mod
import stego_llm.core.encoder as encoder_mod
from stego_llm.llm.mock import MockLlama, mock_create_llm_client

_VOCAB = (
    "the quiet garden morning light breeze soft river stone path leaves whisper "
    "season wander gentle shadow ember willow crossing meadow silence harbor "
    "lantern window story travel slowly golden autumn silver village "
    "thicket brook orchard meadowlark twilight fern hollow"
).split()


def word_mock_get_token_probabilities(llm: MockLlama, prompt: str, num_output: int):
    """Deterministic English-word tokens/logprobs, seeded only by the step counter
    (like `stego_llm.llm.mock`), so encoding and decoding stay in sync."""
    rng = np.random.default_rng(1234 + llm.counter)
    llm.counter += 1
    chosen = rng.choice(_VOCAB, size=min(num_output, len(_VOCAB)), replace=False)
    logprobs = rng.permutation(np.linspace(-0.1, -3.0, len(chosen)).astype(np.float32))
    return {f" {w}": np.float32(lp) for w, lp in zip(chosen, logprobs)}

MESSAGE = b"meet me at the park"
INITIAL_PROMPT = "Write a short note about a walk in the park.\n"


def run_roundtrip(message: bytes = MESSAGE, chunk_size: int = 2, num_logprobs: int = 20):
    """Encode `message` with the mock LLM and decode it back. Returns (carrier, recovered)."""
    for mod in (encoder_mod, decoder_mod):
        mod.create_llm_client = mock_create_llm_client
        mod.get_token_probabilities = word_mock_get_token_probabilities

    carrier = encoder_mod.main_encode(
        initial_prompt=INITIAL_PROMPT,
        msg=message,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
    )
    recovered = decoder_mod.main_decode(
        encoded_prompt=carrier,
        initial_prompt=INITIAL_PROMPT,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
    )
    return carrier, recovered


def main() -> bool:
    carrier, recovered = run_roundtrip()
    print("Carrier text (mock tokens):")
    print(carrier)
    print(f"\nRecovered message: {recovered!r}")
    ok = recovered == MESSAGE
    print("Round-trip:", "SUCCESS" if ok else f"FAILED (expected {MESSAGE!r})")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
