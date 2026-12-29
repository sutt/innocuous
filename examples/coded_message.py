"""A complete innocuous coded message, with no model download.

Hides ``b"hello world"`` inside an iambic pentameter stanza, recovers it byte for
byte, then changes one word of the stanza and shows the message is gone - the
bytes really are carried by the word choices.

The token probabilities replayed here were recorded from a real llama.cpp run of
Mistral-7B-Instruct (``tests/data/recorded-logits/the-king-1.log``), so the
stanza is what the model actually produced, without a GGUF download.

Run it::

    python examples/coded_message.py

To drive the same two calls with a real model instead, set ``INNOCUOUS_LLM_PATH``
and drop the patches in ``_replay``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional
from unittest.mock import patch

from stego_llm.core import main_decode, main_encode
from stego_llm.llm.mock import (
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)

INITIAL_PROMPT = "Below is an iambic penatameter poem. Complete it:\nThe king"
SECRET = b"hello world"
CHUNK_SIZE = 2

RECORDED_LOG = (
    Path(__file__).resolve().parent.parent
    / "tests"
    / "data"
    / "recorded-logits"
    / "the-king-1.log"
)


def _replay():
    """Point the encoder and the decoder at the recorded token log.

    The log path is absolute, so the example runs from any working directory.
    """
    log_file = str(RECORDED_LOG)
    return (
        patch("stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=3, log_file=log_file),
        ),
        patch("stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=3, log_file=log_file),
        ),
    )


def build_coded_message(secret: bytes = SECRET) -> str:
    """Return the stanza that carries ``secret``."""
    encoder_client, encoder_probs, _, _ = _replay()
    with encoder_client, encoder_probs:
        return main_encode(INITIAL_PROMPT, secret, chunk_size=CHUNK_SIZE)


def read_coded_message(carrier: str) -> Optional[bytes]:
    """Return the message hidden in ``carrier``, or None if it does not decode."""
    _, _, decoder_client, decoder_probs = _replay()
    with decoder_client, decoder_probs:
        return main_decode(carrier, INITIAL_PROMPT, chunk_size=CHUNK_SIZE)


def change_one_word(carrier: str) -> str:
    """Swap the first word of the stanza for a different one."""
    body = carrier[len(INITIAL_PROMPT) :]
    words = body.split(" ")
    words[1] = "rode"
    return INITIAL_PROMPT + " ".join(words)


def main() -> None:
    carrier = build_coded_message()
    recovered = read_coded_message(carrier)

    print("The innocuous text, carrying a hidden message:\n")
    print(carrier.strip())
    print(f"\nrecovered message : {recovered!r}")
    print(f"matches the input : {recovered == SECRET}")

    tampered = change_one_word(carrier)
    after = read_coded_message(tampered)
    print("\nSame stanza, one word changed:")
    print(tampered[len(INITIAL_PROMPT) :].strip())
    print(f"\nrecovered message : {after!r}")
    print(f"still the original: {after == SECRET}")


if __name__ == "__main__":
    main()
