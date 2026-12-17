"""A four-line postcard using Innocuous and a deterministic next-word fixture."""

import logging
from math import log
from unittest.mock import patch

from stego_llm import main_decode, main_encode
from stego_llm.llm import interface

HEADING = "Harbor log\n"
# One row of four words carries a byte. Each column offers four choices.
LINES = (
    ("White Silver Arctic Little", "gulls terns herons plovers",
     "soar circle glide dive", "slowly silently together overhead"),
    ("Red Green Small Bright", "buoys dinghies floats skiffs",
     "bob rock drift rise", "nearby offshore gently together"),
    ("Fishing Wooden Painted Tiny", "boats ferries launches cutters",
     "sail turn race head", "homeward eastward westward northward"),
    ("Golden Harbor Distant Evening", "lights lanterns beacons lamps",
     "flicker glow shine shimmer", "brightly softly faintly again"),
)


def next_words(prompt, **options):
    """Return the one-step log probabilities expected by the Llama adapter."""
    lines = prompt.removeprefix(HEADING).split("\n")
    column = len(lines[-1].split())
    if column == 4:
        # A forced separator does not consume any of the message bits.
        probabilities = {"\n": 0.0}
    else:
        choices = LINES[len(lines) - 1][column].split()
        prefix = " " if column else ""
        probabilities = {prefix + word: log(0.25) for word in choices}
    return {"choices": [{"logprobs": {"top_logprobs": [probabilities]}}]}


def postcard(message: str = "TIDE") -> str:
    payload = message.encode("utf-8")
    if len(payload) != len(LINES):
        raise ValueError("Use exactly four UTF-8 bytes, one per line.")

    # Only the model is replaced. Both directions use the package's public API.
    settings = dict(
        initial_prompt=HEADING,
        chunk_size=2,
        num_logprobs=4,
        llm_path="postcard-fixture",
    )
    with patch.object(interface, "Llama", return_value=next_words):
        text = main_encode(msg=payload, **settings)
        recovered = main_decode(encoded_prompt=text, **settings)
    if recovered != payload:
        raise RuntimeError("The postcard failed its round-trip check.")
    return text


if __name__ == "__main__":
    logging.getLogger("stego_llm").setLevel(logging.WARNING)
    print(postcard())
    print("\nVerified message: TIDE")
