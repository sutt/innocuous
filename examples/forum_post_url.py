"""
Hidden-message example: a URL tucked inside an ordinary forum post.

This is the "Hidden Messages" use case from the README: the sender posts what
looks like a chatty hiking trip report, and anyone who knows the prompt, the
model and the settings can recover the URL hidden inside it.

Run it (needs the same small model used to make the documented example):

    # Qwen2.5-0.5B-Instruct, Q4_K_M quant (~490 MB, runs on a laptop CPU)
    # https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF
    export INNOCUOUS_LLM_PATH=/path/to/qwen2.5-0.5b-instruct-q4_k_m.gguf

    python examples/forum_post_url.py            # decode the documented post
    python examples/forum_post_url.py --encode   # re-encode, then decode it

Decoding only works with the exact same model file, prompt, chunk_size and
num_logprobs that were used to encode. A different model (or, rarely, a
different llama.cpp build) yields different token probabilities, so
`--encode` may produce different wording on your machine; the round trip
still holds. `tests/test_forum_post_example.py` replays the recorded token
probabilities so the documented example is checked without any model.
"""

import argparse
import sys

from stego_llm import main_decode, main_encode

SECRET = b"github.com/sutt/innocuous"

INITIAL_PROMPT = (
    "Posted in r/hiking by trailmix_42:\n\n"
    "Just got back from a weekend in the White Mountains and"
)

CHUNK_SIZE = 2
NUM_LOGPROBS = 100

# Generated with Qwen2.5-0.5B-Instruct Q4_K_M, llama-cpp-python 0.3.19 (CPU).
FORUM_POST = (
    " it has me in awe once again about how beautiful they are in the"
    " summertime with all the snow melting off and all the greenery in bloom"
    " with lots of trees in full bloom at the same time with a nice cool"
    " temperature that makes it a very good place to start a weekend trip and"
    " to end the day in the evenings after the hike is complete in one piece"
    " without a hitch and not to mention having the best food ever and a very"
    " healthy lunch with lots of greens on board with lots of veggies in a"
    " healthy way to help keep the calorie count under"
)


def encode(llm_path=None, log_file=None) -> str:
    """Hide SECRET in a fresh forum post and return only the generated post."""
    covertext = main_encode(
        initial_prompt=INITIAL_PROMPT,
        msg=SECRET,
        chunk_size=CHUNK_SIZE,
        num_logprobs=NUM_LOGPROBS,
        llm_path=llm_path,
        log_file=log_file,
    )
    return covertext[len(INITIAL_PROMPT) :]


def decode(post: str, llm_path=None):
    """Recover the hidden bytes from a post (without the initial prompt)."""
    return main_decode(
        encoded_prompt=INITIAL_PROMPT + post,
        initial_prompt=INITIAL_PROMPT,
        chunk_size=CHUNK_SIZE,
        num_logprobs=NUM_LOGPROBS,
        llm_path=llm_path,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--llm-path", help="GGUF file (default: $INNOCUOUS_LLM_PATH)")
    parser.add_argument(
        "--encode", action="store_true", help="generate a new post instead of using the documented one"
    )
    parser.add_argument("--log-file", help="record token probabilities while encoding")
    args = parser.parse_args()

    if args.encode:
        print(f"hiding: {SECRET!r}\n")
        post = encode(args.llm_path, args.log_file)
    else:
        post = FORUM_POST

    print(INITIAL_PROMPT + post + "\n")
    recovered = decode(post, args.llm_path)
    print(f"recovered: {recovered!r}")

    if recovered != SECRET:
        print("round trip FAILED (is this the same model the post was made with?)")
        sys.exit(1)
    print("done. the URL was hiding in the trip report.")


if __name__ == "__main__":
    main()
