"""Innocuous coded message example (closes #1).

Demonstrates hiding a secret message inside an ordinary-looking poem and
recovering the exact original bytes with `stego_llm.main_encode` and
`stego_llm.main_decode`.

Two modes are supported:
  1. Replay mode (default, zero model download): replays real recorded
     Mistral-7B-Instruct token logprobs from `tests/data/recorded-logits/`
     so anyone can verify the full encode -> covertext -> decode cycle
     immediately without downloading a 4 GB GGUF file.
  2. Live LLM mode (`--llm-path /path/to/model.gguf` or `INNOCUOUS_LLM_PATH`):
     encodes and decodes any custom UTF-8 message and prompt using a local
     llama.cpp model.
"""

from __future__ import annotations

import argparse
import os
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent

REPLAY_PRESETS: dict[str, dict[str, object]] = {
    "hello_world": {
        "initial_prompt": "Below is an iambic penatameter poem. Complete it:\nThe king",
        "message": b"hello world",
        "chunk_size": 2,
        "num_logprobs": 100,
        "log_file": "the-king-1.log",
    },
    "groovy_baby": {
        "initial_prompt": "Below is an iambic penatameter poem. Complete it:\nThe king",
        "message": b"groovy baby",
        "chunk_size": 3,
        "num_logprobs": 100,
        "log_file": "the-king-4.log",
    },
}


def run_replay_example(preset: str = "hello_world") -> dict[str, object]:
    """Run a deterministic encode/decode round-trip using recorded logits."""
    if preset not in REPLAY_PRESETS:
        raise ValueError(f"Unknown preset '{preset}'. Choose from: {', '.join(REPLAY_PRESETS)}")

    cfg = REPLAY_PRESETS[preset]
    initial_prompt = str(cfg["initial_prompt"])
    secret_message = bytes(cfg["message"])  # type: ignore[arg-type]
    chunk_size = int(cfg["chunk_size"])  # type: ignore[arg-type]
    num_logprobs = int(cfg["num_logprobs"])  # type: ignore[arg-type]
    log_file = str(cfg["log_file"])

    from stego_llm.core import main_decode, main_encode
    from stego_llm.llm.mock import (
        create_mock_get_token_probabilities,
        mock_create_llm_client,
    )

    with ExitStack() as stack:
        stack.enter_context(patch("stego_llm.core.encoder.create_llm_client", new=mock_create_llm_client))
        stack.enter_context(
            patch(
                "stego_llm.core.encoder.get_token_probabilities",
                new=create_mock_get_token_probabilities(version=3, log_file=log_file),
            )
        )
        stack.enter_context(patch("stego_llm.core.decoder.create_llm_client", new=mock_create_llm_client))
        stack.enter_context(
            patch(
                "stego_llm.core.decoder.get_token_probabilities",
                new=create_mock_get_token_probabilities(version=3, log_file=log_file),
            )
        )

        encoded_prompt = main_encode(
            initial_prompt=initial_prompt,
            msg=secret_message,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
        )
        decoded_message = main_decode(
            encoded_prompt=encoded_prompt,
            initial_prompt=initial_prompt,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
        )

    assert decoded_message == secret_message, (
        f"Round-trip mismatch: expected {secret_message!r}, got {decoded_message!r}"
    )
    return {
        "mode": "replay",
        "preset": preset,
        "initial_prompt": initial_prompt,
        "covertext": encoded_prompt[len(initial_prompt) :],
        "encoded_prompt": encoded_prompt,
        "original_message": secret_message,
        "decoded_message": decoded_message,
    }


def run_live_example(
    *,
    message: str,
    initial_prompt: str,
    chunk_size: int = 3,
    num_logprobs: int = 100,
    llm_path: str | None = None,
) -> dict[str, object]:
    """Run an encode/decode round-trip against a real local llama.cpp GGUF model."""
    from stego_llm import main_decode, main_encode

    secret_bytes = message.encode("utf-8")
    encoded_prompt = main_encode(
        initial_prompt=initial_prompt,
        msg=secret_bytes,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
        llm_path=llm_path,
    )
    decoded_message = main_decode(
        encoded_prompt=encoded_prompt,
        initial_prompt=initial_prompt,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
        llm_path=llm_path,
    )
    assert decoded_message == secret_bytes, (
        f"Round-trip mismatch: expected {secret_bytes!r}, got {decoded_message!r}"
    )
    return {
        "mode": "live",
        "initial_prompt": initial_prompt,
        "covertext": encoded_prompt[len(initial_prompt) :],
        "encoded_prompt": encoded_prompt,
        "original_message": secret_bytes,
        "decoded_message": decoded_message,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Encode and decode an innocuous coded message.")
    parser.add_argument(
        "--preset",
        choices=sorted(REPLAY_PRESETS.keys()),
        default="hello_world",
        help="Recorded replay preset to run when no --llm-path is given (default: hello_world).",
    )
    parser.add_argument(
        "--llm-path",
        default=None,
        help="Path to a local GGUF model for live encoding (overrides replay mode).",
    )
    parser.add_argument(
        "--message",
        default="the message could be anything",
        help="Secret UTF-8 message to encode in live mode.",
    )
    parser.add_argument(
        "--prompt",
        default="Write a brief postcard from a sunny afternoon in a botanical garden.\n",
        help="Initial prompt for covertext generation in live mode.",
    )
    parser.add_argument("--chunk-size", type=int, default=3, help="Bits per token in live mode (default: 3).")
    parser.add_argument("--num-logprobs", type=int, default=100, help="Candidate logprobs in live mode (default: 100).")
    args = parser.parse_args(argv)

    llm_path = args.llm_path or os.environ.get("INNOCUOUS_LLM_PATH")
    if llm_path and args.llm_path is not None:
        result = run_live_example(
            message=args.message,
            initial_prompt=args.prompt,
            chunk_size=args.chunk_size,
            num_logprobs=args.num_logprobs,
            llm_path=llm_path,
        )
    else:
        result = run_replay_example(preset=args.preset)

    print(f"=== Innocuous Coded Message ({result['mode']} mode) ===")
    print(f"Secret message : {result['original_message']!r}")
    print("\n--- Innocuous Covertext ---")
    print(f"{result['initial_prompt']}{result['covertext']}")
    print("\n--- Decoded Verification ---")
    print(f"Recovered bytes: {result['decoded_message']!r}")
    print("Status         : EXACT MATCH")
    return 0


if __name__ == "__main__":
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    raise SystemExit(main())
