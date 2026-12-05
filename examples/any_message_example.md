# Example: encode an arbitrary message ("the message could be anything")

This example encodes the arbitrary message **`the message could be anything`**
into an innocuous LLM-style passage and decodes it back, reproducing the
[README TODO](https://github.com/sutt/innocuous#todo) request for "one more
example inside a detail tag where message is 'the message could be anything'".

The real [`main_encode`][main_encode] / [`main_decode`][main_decode] functions
require an LLM (llama-cpp-python) and a model weight file. To keep this example
**self-contained, offline and reproducible** the LLM is mocked with the repo's
own simulation fixtures (see `stego_llm.llm.mock`), exactly as in
`tests/test_simulate_llm.py`. No network calls and no API keys are used.

<details>
<summary>Reproducible encode/decode (click to expand)</summary>

```python
from unittest import mock

from stego_llm.core import main_decode, main_encode
from stego_llm.llm.mock import (
    create_mock_get_token_probabilities,
    mock_create_llm_client,
)


def override_filter(toks):
    """Keep every mock token selectable (mock v1 tokens contain digits)."""
    return toks


# --- mock the LLM so the example runs offline and deterministically ----------
mocker = mock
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
mocker.patch("stego_llm.core.encoder.pre_selection_filter", new=override_filter)
mocker.patch("stego_llm.core.encoder.post_selection_filter", new=override_filter)
mocker.patch("stego_llm.core.decoder.pre_selection_filter", new=override_filter)
mocker.patch("stego_llm.core.decoder.post_selection_filter", new=override_filter)

# --- the message could be anything -------------------------------------------
initial_prompt = "Write a short innocuous paragraph about a sunny day:\n"
secret_message = b"the message could be anything"
chunk_size = 2

encoded_prompt = main_encode(
    initial_prompt,
    secret_message,
    chunk_size=chunk_size,
)
print("encoded_prompt:", repr(encoded_prompt))

decoded_message = main_decode(
    encoded_prompt,
    initial_prompt,
    chunk_size=chunk_size,
)
print("decoded_message:", decoded_message)

assert decoded_message == secret_message
print("round trip OK")
```

With a real LLM you would call the same two functions without mocking:

```python
from stego_llm import main_encode, main_decode

encoded = main_encode(
    initial_prompt="Write a short innocuous paragraph about a sunny day:\n",
    msg=b"the message could be anything",
    chunk_size=2,
    num_logprobs=100,
    llm_path="/path/to/model.gguf",
)
decoded = main_decode(
    encoded_prompt=encoded,
    initial_prompt="Write a short innocuous paragraph about a sunny day:\n",
    chunk_size=2,
)
assert decoded == b"the message could be anything"
```

</details>

## Commands to reproduce

Install the repo and its dev dependencies:

```bash
git clone https://github.com/sutt/innocuous
cd innocuous
uv sync --dev   # or: pip install -e .[dev]
```

Run the round-trip test (offline, no model weights needed):

```bash
uv run pytest tests/test_any_message_example.py -v
# or: python -m pytest tests/test_any_message_example.py -v
```

Run the full suite (slow LLM tests are skipped unless `INNOCUOUS_LLM_PATH` is set):

```bash
uv run pytest -q
```

## API used

Only APIs that exist in this repo:

- `stego_llm.core.main_encode(initial_prompt, msg: bytes, chunk_size=2, num_logprobs=100, llm_path=None, ...)` -> `str`
- `stego_llm.core.main_decode(encoded_prompt, initial_prompt, chunk_size=2, num_logprobs=100, llm_path=None, ...)` -> `bytes | None`
- `stego_llm.llm.mock.mock_create_llm_client`
- `stego_llm.llm.mock.create_mock_get_token_probabilities(version=1)`

[main_encode]: ../stego_llm/core/encoder.py
[main_decode]: ../stego_llm/core/decoder.py
