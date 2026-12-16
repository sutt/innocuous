# A harbor postcard in four bytes

The harbor log carries the UTF-8 bytes of `TIDE` in four lines of verse. Run it twice to see the same text, or change one byte to see which line changes.

## Run from the Innocuous checkout

This example belongs in [sutt/innocuous](https://github.com/sutt/innocuous/tree/a60f5c6a036eda581d4a476559e349d68df5900b). If you received the example as a ZIP, extract it into the checkout root so `examples/harbor_postcard.py` and `tests/test_harbor_postcard.py` sit alongside the existing examples and tests. Use an environment with Python 3.12 and the project's dependencies installed. To install the project in a fresh environment, run `python -m pip install -e .` from that root.

~~~console
python -m examples.harbor_postcard
~~~

~~~text
Harbor log
Silver terns circle slowly
Green buoys drift offshore
Wooden boats turn homeward
Harbor lights glow softly

Verified message: TIDE
~~~

## Read the first line by hand

The prompt ends after the heading. Each following word has four possibilities in the order given in `LINES`. Their zero-based indexes represent `00`, `01`, `10` and `11`. For example, `Silver` is the second adjective, so it represents `01`. The next two words also take the second choice, and `slowly` takes the first. Together the four pairs give `01010100`, the byte for `T`. A required newline between verses carries zero bits.

`postcard` temporarily substitutes a deterministic next-word function for the Llama constructor. The function provides four equally likely words or one forced newline. Innocuous's own `main_encode` and `main_decode` select and recover the text. The example compares the recovered bytes with the input before printing the result. The project still imports its usual Python bindings. The example runs offline without downloading model weights.

## Try a change

~~~console
python -c "from examples.harbor_postcard import postcard; print(postcard('TIME'))"
python -m unittest discover -s tests -p test_harbor_postcard.py -v
~~~

Only the third line changes. Exactly four UTF-8 bytes fit, so `雪!` also works. The tests check the complete verse, restoration of the adapter, a single changed byte, a multibyte input and rejected lengths. Tested with Python 3.12 and `llama-cpp-python` 0.3.38.
