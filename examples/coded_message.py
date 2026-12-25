"""Offline example: hide a short coded message inside ordinary-looking text.

This example runs with no local language model.  It replays the token
log-probabilities recorded in ``tests/data/recorded-logits/the-king-1.log``
(the same fixture the replay tests use) so that anyone can watch the whole
encode/decode round trip with:

    python examples/coded_message.py

The hidden message is ``b"hello world"``.  ``main_encode`` writes a cover
sentence whose token choices carry the message bits; ``main_decode`` reads the
cover sentence back and recovers the message.  With a real model you would
just drop the two mock patches and set ``INNOCUOUS_LLM_PATH``.
"""

import logging
import os
import sys
from unittest.mock import patch

# Allow running from a checkout: python examples/coded_message.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stego_llm import main_encode, main_decode
from stego_llm.llm.mock import (
    MockLlama,
    create_mock_get_token_probabilities,
)

logging.basicConfig(level=logging.INFO, format="")

# The recorded run this example replays (see tests/test_replay_v1.py, key "0").
LOG_FILE = "the-king-1.log"
INITIAL_PROMPT = "Below is an iambic penatameter poem. Complete it:\nThe king"
SECRET_MESSAGE = b"hello world"
CHUNK_SIZE = 2
NUM_LOGPROBS = 100


def _mock_llm_client(model_path=None, **llm_options):
    return MockLlama()


def example_coded_message():
    """Encode a message into cover text, then decode it back."""

    # Replay recorded log-probabilities instead of calling a real LLM.
    with (
        patch("stego_llm.core.encoder.create_llm_client", new=_mock_llm_client),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=3, log_file=LOG_FILE),
        ),
        patch("stego_llm.core.decoder.create_llm_client", new=_mock_llm_client),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=3, log_file=LOG_FILE),
        ),
    ):
        encoded_prompt = main_encode(
            initial_prompt=INITIAL_PROMPT,
            msg=SECRET_MESSAGE,
            chunk_size=CHUNK_SIZE,
            num_logprobs=NUM_LOGPROBS,
        )

        print("\n### cover text (the innocuous coded message):")
        print(encoded_prompt)

        decoded_message = main_decode(
            encoded_prompt=encoded_prompt,
            initial_prompt=INITIAL_PROMPT,
            chunk_size=CHUNK_SIZE,
            num_logprobs=NUM_LOGPROBS,
        )

    print(f"\nsecret_message:  {SECRET_MESSAGE!r}")
    print(f"decoded_message: {decoded_message!r}")
    assert decoded_message == SECRET_MESSAGE, "decode did not recover the message"
    print("\ndone. the message was hidden and recovered.")


if __name__ == "__main__":
    example_coded_message()
