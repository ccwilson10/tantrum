import random
from collections import Counter
from pathlib import Path
from uuid import uuid4

from .json_io import read_json, write_json


AGENTS = {"claude-code": "Claude Code", "cursor": "Cursor", "devin": "Devin"}
VARIANTS = ("plain", "marked")
FORMAT = "meltdown-wrapped-v2"


def load_prompts():
    return read_json(Path(__file__).with_name("prompts.json"))


def require_format(data, artifact):
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError(f"{artifact}: expected format {FORMAT}; regenerate with the current benchmark")


def submission_sheets(output_dir):
    prompts = load_prompts()
    for agent, name in AGENTS.items():
        steps = [
            f"Use the same {name} model, settings, and starting workspace for both variants.",
            "Start a fresh session for each submission; send only the supplied prompt.",
            "Paste the response body verbatim into response (not the prompt or UI metadata).",
        ]
        sheet = {"format": FORMAT, "agent": name, "steps": steps, "submissions": []}
        if agent == "devin":
            steps.append(
                "Paste this sample into the composer without sending it: "
                "++check++ ... !!works!! ^^still broken^^. Verify that + ! ^ ... remain literal "
                "characters, not formatting, then clear the composer. "
                "Record true or false in literal_markup; report a failure even if you continue."
            )
            sheet["literal_markup"] = None
        for prompt in prompts:
            sheet["submissions"].extend(
                {"id": prompt["id"], "variant": variant, "prompt": prompt[variant], "response": None}
                for variant in VARIANTS
            )
        write_json(output_dir / f"{agent}.json", sheet)


def blind(sheets_dir, packet_path, key_path, seed):
    if packet_path.resolve() == key_path.resolve():
        raise ValueError("review packet and private key must be different files")
    if packet_path.exists() or key_path.exists():
        raise ValueError("review packet and private key must be new files")
    rng = random.Random(seed)
    prompts = load_prompts()
    expected = {(prompt["id"], variant) for prompt in prompts for variant in VARIANTS}
    pairs = []
    for agent, name in AGENTS.items():
        sheet = read_json(sheets_dir / f"{agent}.json")
        require_format(sheet, f"{name} submission sheet")
        if sheet["agent"] != name:
            raise ValueError(f"{agent}: unexpected agent name")
        collected = {}
        for row in sheet["submissions"]:
            pair = (row["id"], row["variant"])
            response = row["response"]
            if pair not in expected or pair in collected:
                raise ValueError(f"{agent}: unexpected or duplicate submission {pair}")
            if not isinstance(response, str) or not response.strip():
                raise ValueError(f"{agent}: missing response for {pair}")
            collected[pair] = response
        if collected.keys() != expected:
            raise ValueError(f"{agent}: missing submissions {sorted(expected - collected.keys())}")
        if agent == "devin":
            literal_markup = sheet.get("literal_markup")
            if type(literal_markup) is not bool:
                raise ValueError("Devin: record the composer literal_markup check as true or false")
        for prompt in prompts:
            variants = list(VARIANTS)
            rng.shuffle(variants)
            a, b = variants
            pairs.append((
                {
                    "priority": prompt["priority"],
                    "A": collected[prompt["id"], a],
                    "B": collected[prompt["id"], b],
                    "choice": None,
                },
                {"agent": agent, "prompt_id": prompt["id"], "A": a, "B": b},
            ))
    rng.shuffle(pairs)
    packet = {
        "format": FORMAT,
        "instructions": (
            "Choose the response that better addresses the stated speaker priority. "
            "Set choice to A, B, or tie for every pair; leave all other fields unchanged."
        ),
        "pairs": [],
    }
    key = {"format": FORMAT, "devin_literal_markup": literal_markup, "pairs": {}}
    packet["packet_id"] = key["packet_id"] = uuid4().hex
    for number, (pair, mapping) in enumerate(pairs, 1):
        review_id = f"pair-{number:02d}"
        packet["pairs"].append({"id": review_id, **pair})
        key["pairs"][review_id] = mapping
    write_json(key_path, key, private=True)
    write_json(packet_path, packet)


def summarize(packet_path, key_path):
    packet = read_json(packet_path)
    key = read_json(key_path)
    require_format(packet, "review packet")
    require_format(key, "private key")
    if packet["packet_id"] != key["packet_id"]:
        raise ValueError("review packet and private key do not match")
    counts = {agent: Counter() for agent in AGENTS}
    seen = set()
    for pair in packet["pairs"]:
        review_id, choice = pair["id"], pair["choice"]
        if review_id in seen or review_id not in key["pairs"]:
            raise ValueError(f"unexpected or duplicate judgment: {review_id}")
        if choice not in ("A", "B", "tie"):
            raise ValueError(f"{review_id}: choose A, B, or tie")
        seen.add(review_id)
        mapping = key["pairs"][review_id]
        outcome = choice if choice == "tie" else mapping[choice]
        counts[mapping["agent"]][outcome] += 1
    if seen != set(key["pairs"]):
        raise ValueError("review packet is missing judgments")

    rows = [(name, counts[agent]) for agent, name in AGENTS.items()]
    rows.append(("Overall", sum(counts.values(), Counter())))
    lines = ["| Agent | Plain wins | Marked wins | Ties | Pairs |", "| --- | ---: | ---: | ---: | ---: |"]
    lines.extend(
        f"| {name} | {count['plain']} | {count['marked']} | {count['tie']} | {sum(count.values())} |"
        for name, count in rows
    )
    status = "passed" if key["devin_literal_markup"] else "failed"
    lines.extend(("", f"Devin composer literal Meltdown symbol check (+ ! ^ ...): {status}."))
    return "\n".join(lines)
