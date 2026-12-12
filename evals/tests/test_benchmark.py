import os
import re

import pytest

from evals.__main__ import main
from evals.json_io import read_json, write_json


@pytest.fixture
def collected(tmp_path):
    sheets = tmp_path / "sheets"
    assert main(["sheets", str(sheets)]) == 0
    for path in sorted(sheets.glob("*.json")):
        sheet = read_json(path)
        if path.stem == "devin":
            assert any(
                "++check++ ... !!works!! ^^still broken^^" in step and "+ ! ^ ... remain literal" in step
                for step in sheet["steps"]
            )
            sheet["literal_markup"] = True
        rows = sheet["submissions"]
        assert len(rows) == 20
        assert len({row["id"] for row in rows}) == 10
        prompts = {(row["id"], row["variant"]): row["prompt"] for row in rows}
        for prompt_id, variant in prompts:
            if variant == "marked":
                marked = prompts[prompt_id, variant]
                prompt, count = re.subn(
                    r"(?<!\S)(\+{1,3}|!{1,3}|\^{1,3})(\w(?:[^+!^]*?\w)?)\1(?=[\s.?]|$)|(?<= )\.{3}(?= )",
                    r"\2",
                    marked,
                )
                assert count > 0
                assert prompt.split() == prompts[prompt_id, "plain"].split()
        for index, row in enumerate(rows):
            row["response"] = f"Response {path.stem[:1]}{index}"
        path.unlink()
        write_json(path, sheet)
    return sheets


def test_blind_and_summarize(tmp_path, collected, capsys):
    packet_path = tmp_path / "public" / "packet.json"
    key_path = tmp_path / "private" / "key.json"
    assert main(["blind", str(collected), str(packet_path), str(key_path), "--seed", "40"]) == 0
    if os.name == "posix":
        assert key_path.stat().st_mode & 0o077 == 0
    packet, key = read_json(packet_path), read_json(key_path)
    assert len(packet["pairs"]) == 30
    assert {mapping["A"] for mapping in key["pairs"].values()} == {"plain", "marked"}
    assert [mapping["agent"] for mapping in key["pairs"].values()][:10] != ["claude-code"] * 10
    for pair in packet["pairs"]:
        assert set(pair) == {"id", "priority", "A", "B", "choice"}
        mapping = key["pairs"][pair["id"]]
        sheet = read_json(collected / f"{mapping['agent']}.json")
        responses = {(row["id"], row["variant"]): row["response"] for row in sheet["submissions"]}
        for position in ("A", "B"):
            assert pair[position] == responses[mapping["prompt_id"], mapping[position]]
        if mapping["agent"] == "cursor":
            pair["choice"] = "tie"
        else:
            winner = "marked" if mapping["agent"] == "claude-code" else "plain"
            pair["choice"] = "A" if mapping["A"] == winner else "B"
    judgments = tmp_path / "judgments.json"
    write_json(judgments, packet)
    assert main(["summarize", str(judgments), str(key_path)]) == 0
    result = capsys.readouterr().out
    assert "| Claude Code | 0 | 10 | 0 | 10 |" in result
    assert "| Cursor | 0 | 0 | 10 | 10 |" in result
    assert "| Devin | 10 | 0 | 0 | 10 |" in result
    assert "| Overall | 10 | 10 | 10 | 30 |" in result
    assert "Devin composer literal Meltdown symbol check (+ ! ^ ...): passed." in result


def test_blind_requires_composer_check(tmp_path, collected, capsys):
    devin = collected / "devin.json"
    sheet = read_json(devin)
    sheet["literal_markup"] = None
    devin.unlink()
    write_json(devin, sheet)
    packet, key = tmp_path / "review.json", tmp_path / "key.json"
    with pytest.raises(SystemExit, match="2"):
        main(["blind", str(collected), str(packet), str(key)])
    assert "record the composer literal_markup check" in capsys.readouterr().err
    assert not packet.exists() and not key.exists()


@pytest.mark.parametrize("legacy_version", [None, "meltdown-wrapped-v1"])
def test_blind_rejects_legacy_sheets(tmp_path, collected, capsys, legacy_version):
    devin = collected / "devin.json"
    sheet = read_json(devin)
    if legacy_version is None:
        del sheet["format"]
    else:
        sheet["format"] = legacy_version
    devin.unlink()
    write_json(devin, sheet)
    packet, key = tmp_path / "review.json", tmp_path / "key.json"
    with pytest.raises(SystemExit, match="2"):
        main(["blind", str(collected), str(packet), str(key)])
    assert "Devin submission sheet: expected format meltdown-wrapped-v2" in capsys.readouterr().err
    assert not packet.exists() and not key.exists()


@pytest.mark.parametrize("legacy_artifact, name", [("packet", "review packet"), ("key", "private key")])
@pytest.mark.parametrize("legacy_version", [None, "meltdown-wrapped-v1"])
def test_summarize_rejects_legacy_artifacts(tmp_path, collected, capsys, legacy_artifact, name, legacy_version):
    packet, key = tmp_path / "review.json", tmp_path / "key.json"
    assert main(["blind", str(collected), str(packet), str(key)]) == 0
    path = packet if legacy_artifact == "packet" else key
    data = read_json(path)
    if legacy_version is None:
        del data["format"]
    else:
        data["format"] = legacy_version
    path.unlink()
    write_json(path, data)
    with pytest.raises(SystemExit, match="2"):
        main(["summarize", str(packet), str(key)])
    result = capsys.readouterr()
    assert f"{name}: expected format meltdown-wrapped-v2" in result.err
    assert not result.out


def test_summarize_requires_completed_judgments(tmp_path, collected, capsys):
    packet, key = tmp_path / "review.json", tmp_path / "key.json"
    assert main(["blind", str(collected), str(packet), str(key)]) == 0
    with pytest.raises(SystemExit, match="2"):
        main(["summarize", str(packet), str(key)])
    assert "pair-01: choose A, B, or tie" in capsys.readouterr().err
