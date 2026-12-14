import pytest

from examples.coded_message import REPLAY_PRESETS, main, run_replay_example


@pytest.mark.parametrize("preset", sorted(REPLAY_PRESETS.keys()))
def test_coded_message_replay_presets(preset: str) -> None:
    result = run_replay_example(preset=preset)
    assert result["decoded_message"] == result["original_message"]
    assert isinstance(result["covertext"], str)
    assert len(result["covertext"]) > 0


def test_coded_message_cli_replay(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--preset", "hello_world"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "EXACT MATCH" in captured.out
    assert "b'hello world'" in captured.out
