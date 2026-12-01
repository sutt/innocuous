"""Make an innocuous coded message - a demo that runs without a model file.

The library normally reads next-token probabilities from a llama.cpp model. This
example swaps that reader for a small deterministic stand-in, so the encode and
decode round trip runs on any machine with no model download: the carrier text
is still built by the same encoder, the message still hides in the choice of
words, and nothing about the format is faked.

Run:
    python examples/coded_message.py
    python examples/coded_message.py --secret "meet me at the docks" --chunk-size 2

To use a real model instead, set INNOCUOUS_LLM_PATH and pass --model, and the
example skips the stand-in and talks to llama.cpp as usual.
"""

import argparse
import hashlib
import random
import sys

import stego_llm.core.decoder as decoder
import stego_llm.core.encoder as encoder
from stego_llm import main_encode, main_decode

# A small, ordinary-sounding vocabulary: every token passes the library's own
# text filters (a leading space and letters only), so the encoder can pick it.
VOCABULARY = [
    " lantern", " meadow", " willow", " ember", " orchard", " sparrow",
    " marble", " thistle", " harbour", " violin", " cinder", " pebble",
    " garden", " ribbon", " walnut", " kettle", " attic", " compass",
]


def stand_in_probabilities(llm, prompt, num_output=100):
    """Return next-token logprobs for a prompt, deterministically.

    Same prompt -> same tokens and same order, which is all the encoder and the
    decoder need to agree on. Values stay below the 0.7 auto-accept threshold so
    the message really rides on the token choice, not on a shortcut.
    """
    seed = int(hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:8], 16)
    rng = random.Random(seed)
    words = VOCABULARY[:]
    rng.shuffle(words)
    picked = words[: max(num_output, 8)]
    return {tok: -1.0 - (i * 0.25) for i, tok in enumerate(picked)}


class _StandInModel:
    """Stands in for the llama.cpp client; the reader above never calls into it."""


def use_stand_in():
    """Point the encoder and decoder at the stand-in model and reader."""
    for module in (encoder, decoder):
        module.get_token_probabilities = stand_in_probabilities
        module.create_llm_client = lambda model_path=None, **kw: _StandInModel()


def main():
    ap = argparse.ArgumentParser(description="Encode a message into innocuous text and decode it back")
    ap.add_argument("--secret", default="the cake is a lie",
                    help="the message to hide (default: %(default)s)")
    ap.add_argument("--prompt", default="Once upon a time in a quiet village,",
                    help="the innocuous opening the text grows from")
    ap.add_argument("--chunk-size", type=int, default=2,
                    help="bits hidden per generated token (2 or 3 works well)")
    ap.add_argument("--num-logprobs", type=int, default=100)
    ap.add_argument("--model", default=None,
                    help="a llama.cpp model path; omit to use the stand-in")
    args = ap.parse_args()

    if args.model:
        print("using a real model:", args.model)
    else:
        use_stand_in()
        print("using the built-in stand-in reader (no model needed)")

    secret = args.secret.encode("utf-8")
    print("\nsecret to hide :", args.secret)

    coded = main_encode(
        initial_prompt=args.prompt,
        msg=secret,
        chunk_size=args.chunk_size,
        num_logprobs=args.num_logprobs,
        llm_path=args.model,
    )
    print("\ncoded message  :", coded)
    print("hidden length  :", len(coded) - len(args.prompt), "characters after the prompt")

    recovered = main_decode(
        encoded_prompt=coded,
        initial_prompt=args.prompt,
        chunk_size=args.chunk_size,
        num_logprobs=args.num_logprobs,
        llm_path=args.model,
    )
    print("\ndecoded again  :", recovered.decode("utf-8", "replace") if recovered else None)

    if recovered != secret:
        print("\nround trip FAILED", file=sys.stderr)
        return 1
    print("\nround trip ok: the innocuous text carried the message and gave it back")
    return 0


if __name__ == "__main__":
    sys.exit(main())
