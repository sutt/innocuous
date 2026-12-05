"""Round-trip check for the "any message" example.

Encodes the arbitrary message ``"the message could be anything"`` into an
innocuous LLM-style passage and decodes it back.

The real :func:`stego_llm.core.main_encode` / :func:`stego_llm.core.main_decode`
require an LLM (llama-cpp-python) and a model weight file, so this test is
fully offline and deterministic: it mocks the LLM client and token-probability
function with the repo's own simulation fixtures (see
``stego_llm.llm.mock``), exactly as ``tests/test_simulate_llm.py`` does. No
network calls and no API keys are used.
"""

import pytest

from stego_llm.core import main_decode, main_encode
from stego_llm.llm.mock import (
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)


def override_filter(toks):
    """Return tokens unchanged; used in tests to keep every mock token selectable."""
    return toks


@pytest.mark.parametrize("chunk_size", [1, 2, 3])
def test_any_message_round_trip(mocker, chunk_size):
    """Encode/decode ``the message could be anything`` round-trips exactly."""

    # Patch where the functions are looked up (core.encoder / core.decoder),
    # not where they are defined (llm.interface).
    mocker.patch(
        "stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client
    )
    mocker.patch(
        "stego_llm.core.encoder.get_token_probabilities",
        new=create_mock_get_token_probabilities(version=1),
    )
    mocker.patch(
        "stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client
    )
    mocker.patch(
        "stego_llm.core.decoder.get_token_probabilities",
        new=create_mock_get_token_probabilities(version=1),
    )
    # v1 mock tokens contain digits, which the default filters drop, so bypass
    # the filters for a deterministic offline simulation.
    mocker.patch("stego_llm.core.encoder.pre_selection_filter", new=override_filter)
    mocker.patch("stego_llm.core.encoder.post_selection_filter", new=override_filter)
    mocker.patch("stego_llm.core.decoder.pre_selection_filter", new=override_filter)
    mocker.patch("stego_llm.core.decoder.post_selection_filter", new=override_filter)

    initial_prompt = "Write a short innocuous paragraph about a sunny day:\n"
    secret_message = b"the message could be anything"

    print(f"\ninitial_prompt: '{initial_prompt}'")
    print(f"secret_message: {secret_message!r}")

    encoded_prompt = main_encode(
        initial_prompt,
        secret_message,
        chunk_size=chunk_size,
    )

    assert encoded_prompt is not None
    assert encoded_prompt != initial_prompt
    print(f"encoded_prompt: '{encoded_prompt}'")

    decoded_message = main_decode(
        encoded_prompt,
        initial_prompt,
        chunk_size=chunk_size,
    )

    print(f"decoded_message: {decoded_message!r}")
    assert decoded_message == secret_message
