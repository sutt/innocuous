"""Issue #1: coded-message example must round-trip with no model download (mock LLM)."""

import sys
import types

# examples/__init__ imports stego_llm (which imports llama_cpp) before the example
# module runs. Install the same import-stub as the example when llama_cpp is absent
# (no-op when the real package is installed, as in CI).
if "llama_cpp" not in sys.modules:
    try:
        import llama_cpp  # noqa: F401
    except ImportError:
        _stub = types.ModuleType("llama_cpp")

        class _StubLlama:
            def __init__(self, *args, **kwargs):
                raise RuntimeError("llama_cpp not installed; this test uses the mock LLM")

        _stub.Llama = _StubLlama
        _stub.llama_log_set = lambda *args, **kwargs: None

        def _stub_getattr(name):
            def _dummy(*args, **kwargs):
                raise RuntimeError("llama_cpp not installed; this test uses the mock LLM")

            return _dummy

        _stub.__getattr__ = _stub_getattr
        sys.modules["llama_cpp"] = _stub

from examples.coded_message_example import MESSAGE, run_roundtrip


def test_coded_message_roundtrip_no_download():
    _carrier, recovered = run_roundtrip()
    assert recovered == MESSAGE
