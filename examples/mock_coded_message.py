#!/usr/bin/env python3
"""Self-contained coded-message example (no model download needed).

Hides a message inside carrier text with the library's steganography engine
and decodes it again, using the bundled mock LLM so the example runs anywhere -
no llama.cpp, no model weights, no GPU.

Run:
    python examples/mock_coded_message.py
    python examples/mock_coded_message.py "the message could be anything"
"""

from __future__ import annotations

import sys
import types
from pathlib import Path
from unittest.mock import patch

# Allow `python examples/mock_coded_message.py` from a fresh checkout.
_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def _stub_llama_cpp() -> None:
    """The engine imports `llama_cpp` at module level; the mock path never calls it.

    Installing a stub keeps this example runnable on machines without
    llama-cpp-python built (no compiler / no model weights required).
    """
    if "llama_cpp" in sys.modules:
        return
    try:
        import llama_cpp  # noqa: F401  (real package is fine)
        return
    except ImportError:
        pass
    stub = types.ModuleType("llama_cpp")

    class Llama:  # noqa: D401 - placeholder, never instantiated here
        def __init__(self, *args, **kwargs):
            raise RuntimeError(
                "The mock example never uses a real Llama; "
                "create_llm_client is patched to the mock factory."
            )

    stub.Llama = Llama

    def llama_log_set(*_args, **_kwargs):  # noqa: D401 - no-op log sink
        """Accepted by stego_llm.llm.utilities; nothing to silence in mock mode."""

    stub.llama_log_set = llama_log_set
    sys.modules["llama_cpp"] = stub


def _identity(toks):
    """Bypass token filters: mock tokens contain digits, which the default filters drop."""
    return toks


def coded_message(secret: bytes, initial_prompt: str, chunk_size: int = 2):
    """Encode `secret` into a carrier completion, then decode it back."""
    _stub_llama_cpp()
    from stego_llm.llm.mock import (
        mock_create_llm_client,
        create_mock_get_token_probabilities,
    )

    patches = [
        patch("stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=1),
        ),
        patch("stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            new=create_mock_get_token_probabilities(version=1),
        ),
        patch("stego_llm.core.encoder.pre_selection_filter", new=_identity),
        patch("stego_llm.core.encoder.post_selection_filter", new=_identity),
        patch("stego_llm.core.decoder.pre_selection_filter", new=_identity),
        patch("stego_llm.core.decoder.post_selection_filter", new=_identity),
    ]
    for p in patches:
        p.start()
    try:
        from stego_llm.core import main_encode, main_decode

        carrier = main_encode(initial_prompt, secret, chunk_size=chunk_size)
        decoded = main_decode(carrier, initial_prompt, chunk_size=chunk_size)
        return carrier, decoded
    finally:
        for p in patches:
            p.stop()


def main(argv: list[str]) -> int:
    message = (argv[1] if len(argv) > 1 else "the message could be anything").encode()
    initial_prompt = "The secret to life is"

    carrier, decoded = coded_message(message, initial_prompt)

    print(f"initial prompt : {initial_prompt!r}")
    print(f"hidden message : {message!r}")
    print(f"carrier text   : {carrier[len(initial_prompt):]!r}")
    print(f"decoded message: {decoded!r}")

    assert decoded == message, (decoded, message)
    print("\nOK: the coded message round-trips through the mock LLM, bit for bit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
