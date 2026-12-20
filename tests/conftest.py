"""Shared pytest configuration.

`stego_llm.llm.interface` and `stego_llm.llm.utilities` import from the third-party
`llama_cpp` package at module import time. That package needs a native build and a
GGUF weights file to do anything useful, which makes the whole suite uncollectable on
a machine that only wants to run the mocked tests.

None of the tests below call into the real inference path: `test_simulate_llm.py`
patches `create_llm_client` and `get_token_probabilities`, and the CLI tests patch
the encode/decode entry points. So a stub module is enough to import the package.
If the real `llama_cpp` is installed it is used as-is.
"""

import sys
import types

try:  # pragma: no cover - depends on the environment, not on this repo
    import llama_cpp  # noqa: F401
except ModuleNotFoundError:  # pragma: no cover - the stub itself is the point
    _stub = types.ModuleType("llama_cpp")

    class Llama:  # noqa: D101 - placeholder for the real client
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "llama_cpp is stubbed during tests; patch create_llm_client instead"
            )

    def llama_log_set(*args, **kwargs):  # noqa: D103
        return None

    _stub.Llama = Llama
    _stub.llama_log_set = llama_log_set
    sys.modules["llama_cpp"] = _stub
