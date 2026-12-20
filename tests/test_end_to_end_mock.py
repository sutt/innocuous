"""End-to-end encode/decode against the mock LLM.

This mirrors `test_integration.py::test_encode_decode_integration` but follows the
mock style of `test_simulate_llm.py`: no model download and no llama.cpp build, so
it runs in a fraction of a second on any machine.

One subtlety: `stego_llm.core.encoder` and `stego_llm.core.decoder` bind
`get_token_probabilities` at import time, so patching `stego_llm.llm.interface`
is not enough. Each test patches the two core modules before importing
`main_encode` / `main_decode`.
"""

import logging

import pytest

from stego_llm.llm.mock import (
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)

logger = logging.getLogger(__name__)

CORE_MODULES = ("stego_llm.core.encoder", "stego_llm.core.decoder")


def _patch_mock_llm(mocker, version: int):
    """Route both the LLM factory and the token sampler to the procedural mock."""
    for module in CORE_MODULES:
        mocker.patch(f"{module}.create_llm_client", new=mock_create_llm_client)
        mocker.patch(
            f"{module}.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=version),
        )


@pytest.mark.parametrize("version", [2])
@pytest.mark.parametrize(
    "secret_message, chunk_size",
    [
        (b"hey", 2),
        (b"hi", 3),
        (b"\x13\x01", 2),
    ],
)
def test_encode_decode_end_to_end_with_mock(mocker, version, secret_message, chunk_size):
    """Encode a message, then decode the same text. The mock is deterministic."""
    _patch_mock_llm(mocker, version)

    from stego_llm.core import main_decode, main_encode

    initial_prompt = "A great place to visit in boston is the New England Aquarium."
    logger.debug("version=%s chunk_size=%s msg=%r", version, chunk_size, secret_message)

    encoded_prompt = main_encode(
        initial_prompt,
        secret_message,
        chunk_size=chunk_size,
    )
    assert encoded_prompt is not None
    assert encoded_prompt != initial_prompt
    logger.debug("encoded %d chars", len(encoded_prompt))

    decoded_message = main_decode(
        encoded_prompt,
        initial_prompt,
        chunk_size=chunk_size,
    )
    logger.debug("decoded %r", decoded_message)
    assert decoded_message == secret_message
