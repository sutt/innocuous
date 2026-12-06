"""Encode and decode a hidden message WITHOUT downloading any LLM.

Every other example in this folder needs a llama.cpp GGUF model on disk
(multi-GB download). This one does not: it replays REAL token probabilities
that were recorded from an actual model run (tests/data/recorded-logits/
visit-boston-1.log), so the full encode -> decode round-trip runs anywhere
in under a second, byte-exact and deterministic.

Run it from a fresh clone, no installation needed:

    python examples/replay_roundtrip.py

The hidden message is the one the README asks for verbatim: the message
could be anything. It travels inside text that reads as ordinary Boston
travel writing.
"""

from pathlib import Path
import sys
import types
from unittest.mock import patch

# allow running straight from a fresh clone, without `pip install innocuous`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# stego_llm imports llama_cpp at module level even though this example never
# uses the real model (the mock client replaces it). Provide a stub so the
# example runs with zero downloads and zero compiled dependencies.
if "llama_cpp" not in sys.modules:
    _stub = types.ModuleType("llama_cpp")

    class Llama:  # pragma: no cover - never constructed in this example
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "the real model was reached — the replay mock should have "
                "replaced this client (see the patch calls below)"
            )

    def _log_set(cb, *args, **kwargs):  # real one is never called here
        return None

    _stub.Llama = Llama
    _stub.llama_log_set = _log_set
    sys.modules["llama_cpp"] = _stub

from stego_llm.core import main_encode, main_decode
from stego_llm.llm.mock import (
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)

RECORDED_LOG = Path(__file__).resolve().parents[1] / "tests" / "data" / "recorded-logits" / "the-king-3.log"


def example_replay_roundtrip():
    """Encode a hidden message using recorded real logits, then decode it back.

    The recorded logits were produced by a real llama.cpp model completing
    the iambic-pentameter prompt from the README. Replaying them keeps the
    example fully self-contained: real model output, no model on disk.

    To run this against a live model instead, delete the two `patches`
    and pass llm_path to main_encode/main_decode (see random_data.py).
    """
    initial_prompt = "Below is an iambic penatameter poem. Complete it:\nThe king"
    secret_message = b"innocuous"

    # replay the recorded logits as if the model were running locally
    patches = [
        patch("stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(
                version=3, log_file=str(RECORDED_LOG)
            ),
        ),
        patch("stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(
                version=3, log_file=str(RECORDED_LOG)
            ),
        ),
    ]

    with patches[0], patches[1], patches[2], patches[3]:
        carrier_text = main_encode(
            initial_prompt=initial_prompt,
            msg=secret_message,
            chunk_size=2,
            num_logprobs=100,
        )

        recovered = main_decode(
            encoded_prompt=carrier_text,
            initial_prompt=initial_prompt,
            chunk_size=2,
            num_logprobs=100,
        )

    print("covertext (looks like ordinary travel writing):")
    print(carrier_text)
    print()
    print(f"hidden message : {secret_message}")
    print(f"recovered      : {recovered}")
    assert recovered == secret_message, "round-trip failed"
    print("\nround-trip verified: the king's poem carried the message.")


if __name__ == "__main__":
    example_replay_roundtrip()
