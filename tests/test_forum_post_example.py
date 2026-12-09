"""
Checks the documented example in examples/forum_post_url.py without a model,
by replaying the token probabilities recorded when it was generated
(Qwen2.5-0.5B-Instruct Q4_K_M, top 32 logprobs per step kept).

The decoder for this post backtracks once (" summ" vs " summer"), which a
step-counter replay can't follow, so the replay here is keyed by prompt:
encoding walks the log in order and remembers which prompt each step belongs
to; decoding looks probabilities up by prompt, and any prompt the real model
was never asked about (a wrong branch) gets a token that can't match, so the
decoder abandons that branch exactly as it would with the real model.
"""

import pytest

from examples.forum_post_url import (
    CHUNK_SIZE,
    FORUM_POST,
    INITIAL_PROMPT,
    SECRET,
)
from stego_llm.llm.mock import (
    MockLlama,
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)

LOG_FILE = "forum-post-url-1.log"
NUM_LOGPROBS = 32  # what the recorded log keeps; enough for chunk_size=2
DEAD_END = {" Unrecordedbranch": 0.0}  # alpha, so it survives the filters


@pytest.fixture
def recorded_by_prompt(mocker):
    """Encode with the recorded log, capturing prompt -> logprobs."""
    replay = create_mock_get_token_probabilities(version=3, log_file=LOG_FILE)
    by_prompt = {}

    def recording(llm, prompt, num_output=10):
        toks = replay(llm, prompt, num_output)
        by_prompt[prompt] = toks
        return toks

    mocker.patch("stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client)
    mocker.patch("stego_llm.core.encoder.get_token_probabilities", new=recording)
    from stego_llm.core import main_encode

    covertext = main_encode(
        INITIAL_PROMPT, SECRET, chunk_size=CHUNK_SIZE, num_logprobs=NUM_LOGPROBS
    )
    return covertext, by_prompt


def test_forum_post_encodes_to_documented_text(recorded_by_prompt):
    covertext, _ = recorded_by_prompt
    assert covertext == INITIAL_PROMPT + FORUM_POST


def test_forum_post_decodes_to_url(mocker, recorded_by_prompt):
    _, by_prompt = recorded_by_prompt

    def lookup(llm, prompt, num_output=10):
        assert isinstance(llm, MockLlama)
        return by_prompt.get(prompt, DEAD_END)

    mocker.patch("stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client)
    mocker.patch("stego_llm.core.decoder.get_token_probabilities", new=lookup)
    from stego_llm.core import main_decode

    recovered = main_decode(
        INITIAL_PROMPT + FORUM_POST,
        INITIAL_PROMPT,
        chunk_size=CHUNK_SIZE,
        num_logprobs=NUM_LOGPROBS,
    )
    assert recovered == SECRET

