"""Send a greeting in a story, then recover it in a fresh process.

Set INNOCUOUS_LLM_PATH to the same GGUF in both terminals. Tested with
ggml-org/models tinyllamas/stories15M-q4_0.gguf, innocuous 0.2.4,
and llama-cpp-python 0.3.38. Token predictions may vary by backend.

    python examples/spot.py write story.txt
    python examples/spot.py read story.txt
    # Hi

The file contains only the story. Keep the exact prefix and whitespace.
This demo does not provide confidentiality.
"""
import argparse
from pathlib import Path

from stego_llm import main_decode, main_encode

PREFIX = "Once upon a time, there was a"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("write", "read"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    settings = dict(initial_prompt=PREFIX, chunk_size=2, num_logprobs=40)
    if args.mode == "write":
        story = main_encode(msg=b"Hi", **settings)
        with args.path.open("xb") as output:
            output.write(story.encode("utf-8"))
        print(story)
    else:
        story = args.path.read_bytes().decode("utf-8")
        if not story.startswith(PREFIX):
            parser.error("Expected the original story prefix")
        message = main_decode(encoded_prompt=story, **settings)
        print(message.decode("utf-8"))


if __name__ == "__main__":
    main()
