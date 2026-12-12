import sys
import types

try:
    import llama_cpp  # noqa: F401
except ImportError:
    stub = types.ModuleType("llama_cpp")
    stub.Llama = object
    stub.llama_log_set = lambda *args, **kwargs: None
    sys.modules["llama_cpp"] = stub

from examples.coded_message import (
    DEFAULT_MESSAGE,
    DEFAULT_PROMPT,
    run_offline_example,
)


def test_coded_message_offline_roundtrip():
    encoded_prompt, decoded, prompt_table = run_offline_example()

    assert encoded_prompt.startswith(DEFAULT_PROMPT)
    assert len(encoded_prompt) > len(DEFAULT_PROMPT)
    assert decoded == DEFAULT_MESSAGE
    assert len(prompt_table) == 24
    assert "The Aquarium is a world leader" in encoded_prompt
