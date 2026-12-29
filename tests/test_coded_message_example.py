"""Tests for examples/coded_message.py - the offline coded-message example."""

import importlib.util
from pathlib import Path

EXAMPLE = (
    Path(__file__).resolve().parent.parent / "examples" / "coded_message.py"
)


def load_example():
    spec = importlib.util.spec_from_file_location("coded_message_example", EXAMPLE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_round_trip_recovers_the_message():
    """The stanza hides the message and gives it back byte for byte."""
    example = load_example()

    carrier = example.build_coded_message()

    assert example.SECRET.decode() not in carrier
    assert example.read_coded_message(carrier) == example.SECRET


def test_one_changed_word_loses_the_message():
    """Change a word of the stanza and the message no longer decodes."""
    example = load_example()

    carrier = example.build_coded_message()
    tampered = example.change_one_word(carrier)

    assert tampered != carrier
    assert example.read_coded_message(tampered) != example.SECRET
