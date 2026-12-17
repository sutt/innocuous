import unittest

from stego_llm.llm import interface
from examples.harbor_postcard import HEADING, postcard


class PostcardTest(unittest.TestCase):
    def test_known_postcard_and_restore(self):
        original = interface.Llama
        self.assertEqual(
            postcard(),
            HEADING
            + "Silver terns circle slowly\n"
            + "Green buoys drift offshore\n"
            + "Wooden boats turn homeward\n"
            + "Harbor lights glow softly",
        )
        self.assertIs(interface.Llama, original)

    def test_one_changed_byte_changes_only_one_line(self):
        tide = postcard().splitlines()
        time = postcard("TIME").splitlines()
        self.assertEqual([i for i in range(5) if tide[i] != time[i]], [3])

    def test_four_bytes_can_be_two_characters(self):
        self.assertEqual(len(postcard("\u96ea!").splitlines()), 5)

    def test_size_is_measured_in_bytes(self):
        for message in ("", "SEA", "WAVES", "caf\u00e9"):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, "four"):
                postcard(message)


if __name__ == "__main__":
    unittest.main()
