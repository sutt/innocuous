"""Self-contained innocuous coded-message example (Issue #1).

Runs out of the box in offline replay mode using the repository's verified
Mistral-7B-Instruct-v0.2 recorded logits (`tests/data/recorded-logits/visit-boston-1.log`)
and prompt-keyed lookup so decoder backtracking works cleanly without downloading
model weights. Pass `--live` (with `INNOCUOUS_LLM_PATH` or `--llm-path`) to run
against a local GGUF model with any custom prompt and secret message.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import types
from pathlib import Path
from typing import Dict, Tuple
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_FILE = REPO_ROOT / "tests" / "data" / "recorded-logits" / "visit-boston-1.log"
DEFAULT_PROMPT = "A great place to visit in boston is the New England Aquarium."
DEFAULT_MESSAGE = b"hey"
DEFAULT_CHUNK_SIZE = 2
DEFAULT_NUM_LOGPROBS = 100


def _ensure_llama_cpp_importable() -> None:
    """Stub `llama_cpp` only if absent so offline replay works without native builds."""
    try:
        import llama_cpp  # noqa: F401
    except ImportError:
        stub = types.ModuleType("llama_cpp")
        stub.Llama = object
        stub.llama_log_set = lambda *args, **kwargs: None
        sys.modules["llama_cpp"] = stub


def _build_prompt_logprob_table(
    log_path: Path,
    initial_prompt: str,
    secret_message: bytes,
    chunk_size: int,
    num_logprobs: int,
) -> Tuple[str, Dict[str, Dict[str, float]]]:
    """Build a deterministic prompt -> logprobs dictionary from a recorded log."""
    with log_path.open("r", encoding="utf-8") as fh:
        recorded_steps = json.load(fh)

    prompt_table: Dict[str, Dict[str, float]] = {}
    step_index = {"value": 0}

    def recorded_get_token_probabilities(
        _llm: object, prompt: str, num_output: int = 10
    ) -> Dict[str, float]:
        idx = str(step_index["value"])
        if idx not in recorded_steps:
            raise IndexError(f"Recorded logits missing step {idx} in {log_path}")
        step_index["value"] += 1

        probs = recorded_steps[idx]["top_logits"]
        logprobs = {
            tok: math.log(max(float(prob), 1e-12))
            for tok, prob in list(probs.items())[:num_output]
        }
        prompt_table[prompt] = logprobs
        return logprobs

    from stego_llm.core import main_encode

    with (
        patch("stego_llm.core.encoder.create_llm_client", lambda **_: object()),
        patch(
            "stego_llm.core.encoder.get_token_probabilities",
            recorded_get_token_probabilities,
        ),
    ):
        encoded_prompt = main_encode(
            initial_prompt=initial_prompt,
            msg=secret_message,
            chunk_size=chunk_size,
            num_logprobs=num_logprobs,
        )

    return encoded_prompt, prompt_table


def run_offline_example(
    log_path: Path = DEFAULT_LOG_FILE,
) -> Tuple[str, bytes, Dict[str, Dict[str, float]]]:
    """Encode and decode `b'hey'` offline via prompt-keyed recorded logits."""
    _ensure_llama_cpp_importable()
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    encoded_prompt, prompt_table = _build_prompt_logprob_table(
        log_path=log_path,
        initial_prompt=DEFAULT_PROMPT,
        secret_message=DEFAULT_MESSAGE,
        chunk_size=DEFAULT_CHUNK_SIZE,
        num_logprobs=DEFAULT_NUM_LOGPROBS,
    )

    from stego_llm.core import main_decode

    def lookup_token_probabilities(
        _llm: object, prompt: str, num_output: int = 10
    ) -> Dict[str, float]:
        if prompt not in prompt_table:
            raise KeyError(f"Unexpected prompt during decode: {prompt!r}")
        return dict(list(prompt_table[prompt].items())[:num_output])

    with (
        patch("stego_llm.core.decoder.create_llm_client", lambda **_: object()),
        patch(
            "stego_llm.core.decoder.get_token_probabilities",
            lookup_token_probabilities,
        ),
    ):
        decoded = main_decode(
            encoded_prompt=encoded_prompt,
            initial_prompt=DEFAULT_PROMPT,
            chunk_size=DEFAULT_CHUNK_SIZE,
            num_logprobs=DEFAULT_NUM_LOGPROBS,
        )

    if decoded != DEFAULT_MESSAGE:
        raise AssertionError(f"Roundtrip mismatch: expected {DEFAULT_MESSAGE!r}, got {decoded!r}")
    return encoded_prompt, decoded, prompt_table


def run_live_example(
    initial_prompt: str,
    secret_message: bytes,
    chunk_size: int,
    num_logprobs: int,
    llm_path: str | None,
) -> Tuple[str, bytes | None]:
    """Encode and decode using a real local GGUF model via llama-cpp-python."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from stego_llm import main_decode, main_encode

    resolved_path = llm_path or os.environ.get("INNOCUOUS_LLM_PATH")
    if not resolved_path:
        raise SystemExit(
            "Live mode requires --llm-path or INNOCUOUS_LLM_PATH pointing to a .gguf model."
        )

    encoded_prompt = main_encode(
        initial_prompt=initial_prompt,
        msg=secret_message,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
        llm_path=resolved_path,
    )
    decoded = main_decode(
        encoded_prompt=encoded_prompt,
        initial_prompt=initial_prompt,
        chunk_size=chunk_size,
        num_logprobs=num_logprobs,
        llm_path=resolved_path,
    )
    return encoded_prompt, decoded


def main() -> int:
    parser = argparse.ArgumentParser(description="Run a reproducible innocuous coded-message example.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use a real local GGUF model instead of offline recorded-logit replay.",
    )
    parser.add_argument("--llm-path", default=None, help="Path to GGUF weights (live mode).")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="Initial prompt (live mode).")
    parser.add_argument(
        "--message",
        default=DEFAULT_MESSAGE.decode("utf-8"),
        help="Secret UTF-8 text to hide (live mode).",
    )
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--num-logprobs", type=int, default=DEFAULT_NUM_LOGPROBS)
    args = parser.parse_args()

    if args.live:
        secret = args.message.encode("utf-8")
        encoded, decoded = run_live_example(
            initial_prompt=args.prompt,
            secret_message=secret,
            chunk_size=args.chunk_size,
            num_logprobs=args.num_logprobs,
            llm_path=args.llm_path,
        )
        prompt_used = args.prompt
    else:
        encoded, decoded, _ = run_offline_example()
        secret = DEFAULT_MESSAGE
        prompt_used = DEFAULT_PROMPT

    carrier_continuation = encoded[len(prompt_used) :]
    print("Mode:           ", "live GGUF" if args.live else "offline prompt-keyed replay (Mistral-7B-Instruct-v0.2)")
    print("Initial prompt: ", repr(prompt_used))
    print("Secret message: ", secret)
    print("Generated text: ", repr(carrier_continuation))
    print("Full passage:   ", encoded)
    print("Decoded bytes:  ", decoded)
    print("Roundtrip OK:   ", decoded == secret)
    return 0 if decoded == secret else 1


if __name__ == "__main__":
    raise SystemExit(main())
