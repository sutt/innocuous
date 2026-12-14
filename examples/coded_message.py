"""Make an innocuous coded message with zero model download.

Every other example needs a multi-GB llama.cpp GGUF model on disk. This one
does not: it replays real token probabilities recorded from an actual llama.cpp
run (``tests/data/recorded-logits/the-king-1.log``), so the full
encode -> decode round-trip is deterministic and runs in about a second.

Run it from a fresh clone, no install needed:

    python examples/coded_message.py

The carrier text is an ordinary-looking iambic-pentameter poem. The hidden
message is ``hello world``.
"""

from pathlib import Path
import sys
import types
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
RECORDED_LOG = (
    REPO_ROOT / "tests" / "data" / "recorded-logits" / "the-king-1.log"
)

INITIAL_PROMPT = "Below is an iambic penatameter poem. Complete it:\nThe king"
SECRET_MESSAGE = b"hello world"
CHUNK_SIZE = 2
NUM_LOGPROBS = 100


def _ensure_repo_on_path():
    """Allow running straight from a fresh clone without installing."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))


def _stub_llama_cpp_if_missing():
    """Provide the llama_cpp attributes stego_llm imports at module load.

    The replay mock never loads a model, so the compiled dependency is not
    needed. Only stub when the real package is absent.
    """
    try:
        import llama_cpp  # noqa: F401

        return
    except ImportError:
        pass

    stub = types.ModuleType("llama_cpp")

    class Llama:  # pragma: no cover - the replay mock replaces this client
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "the real model was reached; the replay mock should have "
                "replaced this client"
            )

    stub.Llama = Llama
    stub.llama_log_set = lambda *args, **kwargs: None
    sys.modules["llama_cpp"] = stub


def build_coded_message():
    """Encode ``SECRET_MESSAGE`` into a poem, then decode it back.

    Returns:
        tuple[str, bytes]: the generated carrier text and the recovered message.
    """
    _ensure_repo_on_path()
    _stub_llama_cpp_if_missing()

    from stego_llm.core import main_decode, main_encode
    from stego_llm.llm.mock import (
        create_mock_get_token_probabilities,
        mock_create_llm_client,
    )

    replay = create_mock_get_token_probabilities(
        version=3, log_file=str(RECORDED_LOG)
    )

    with (
        patch(
            "stego_llm.core.encoder.create_llm_client",
            new=mock_create_llm_client,
        ),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            new=replay,
        ),
        patch(
            "stego_llm.core.decoder.create_llm_client",
            new=mock_create_llm_client,
        ),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            new=replay,
        ),
    ):
        carrier_text = main_encode(
            initial_prompt=INITIAL_PROMPT,
            msg=SECRET_MESSAGE,
            chunk_size=CHUNK_SIZE,
            num_logprobs=NUM_LOGPROBS,
        )
        recovered = main_decode(
            encoded_prompt=carrier_text,
            initial_prompt=INITIAL_PROMPT,
            chunk_size=CHUNK_SIZE,
            num_logprobs=NUM_LOGPROBS,
        )

    return carrier_text, recovered


def example_coded_message():
    """Print a coded message and prove the hidden data survives decoding."""
    carrier_text, recovered = build_coded_message()

    print("carrier text (an ordinary-looking poem):")
    print(carrier_text)
    print()
    print(f"hidden message : {SECRET_MESSAGE}")
    print(f"recovered      : {recovered}")
    assert recovered == SECRET_MESSAGE, "round-trip failed"
    print("\nround-trip verified: the poem carried the message.")


if __name__ == "__main__":
    example_coded_message()
