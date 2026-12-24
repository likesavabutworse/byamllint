#!/usr/bin/env python3
"""Generate random, syntactically valid YAML files that exercise the line rules.

Usage: gen_line_cases.py OUT_DIR COUNT [SEED]

Run it with a Python that has PyYAML (yamllint's own interpreter works) to drop invalid inputs.

Every file is valid YAML (a mapping of unique keys, or a sequence), so yamllint reports no
syntax error and its output can be compared line for line with byamllint's.
"""
import os
import random
import sys

try:
    import yaml  # PyYAML, to keep only inputs yamllint parses without a syntax error
except ImportError:
    yaml = None

WORDS = ["alpha", "beta", "gamma", "delta", "x", "longer-word", "über", "日本語", "emoji😀", "a/b/c"]


def trail(rng):
    return rng.choice(["", "", "", " ", "  ", "\t", " \t", "\t "])


def long_token(rng, n):
    return "".join(rng.choice("abcdefgh/._-é") for _ in range(n))


def value(rng):
    kind = rng.random()
    if kind < 0.35:
        return " ".join(rng.choice(WORDS) for _ in range(rng.randint(1, 6)))
    if kind < 0.55:
        return "http://example.com/" + long_token(rng, rng.randint(40, 120))
    if kind < 0.75:
        return " ".join(rng.choice(WORDS) for _ in range(rng.randint(10, 30)))
    if kind < 0.85:
        return '"' + long_token(rng, rng.randint(70, 100)) + '"'
    return str(rng.randint(0, 10**6))


def comment(rng):
    hashes = "#" * rng.randint(1, 3)
    body = rng.choice([
        " " + " ".join(rng.choice(WORDS) for _ in range(rng.randint(1, 25))),
        " " + long_token(rng, rng.randint(60, 120)),
        long_token(rng, rng.randint(60, 120)),
        "",
    ])
    return hashes + body


def mapping_doc(rng):
    lines = []
    for i in range(rng.randint(0, 25)):
        r = rng.random()
        if r < 0.12:
            lines.extend([""] * rng.randint(1, 5))
        elif r < 0.22:
            lines.append(" " * rng.choice([0, 0, 2]) + comment(rng) + trail(rng))
        elif r < 0.30:
            lines.append(f"k{i}: |" + trail(rng))
            for _ in range(rng.randint(1, 4)):
                lines.append("  " + value(rng) + trail(rng))
        elif r < 0.36:
            lines.append(f"k{i}:")
            for _ in range(rng.randint(1, 3)):
                lines.append(rng.choice(["  ", ""]) + "- " + value(rng) + trail(rng))
        else:
            lines.append(f"k{i}: {value(rng)}{trail(rng)}")
    if rng.random() < 0.2:
        lines = [""] * rng.randint(1, 3) + lines
    if rng.random() < 0.3:
        lines += [""] * rng.randint(1, 3)
    return lines


def sequence_doc(rng):
    lines = []
    for _ in range(rng.randint(1, 15)):
        r = rng.random()
        if r < 0.15:
            lines.extend([""] * rng.randint(1, 4))
        elif r < 0.25:
            lines.append(comment(rng))
        else:
            lines.append("- " + rng.choice([value(rng), long_token(rng, rng.randint(60, 120))]) + trail(rng))
    return lines


def render(rng, lines):
    style = rng.random()
    if style < 0.6:
        breaks = ["\n"] * len(lines)
    elif style < 0.85:
        breaks = ["\r\n"] * len(lines)
    else:
        breaks = [rng.choice(["\n", "\r\n"]) for _ in lines]
    text = "".join(line + br for line, br in zip(lines, breaks))
    if text and rng.random() < 0.15:
        text = text.rstrip("\r\n")
    if rng.random() < 0.05:
        text = "\ufeff" + text
    return text


def is_valid(text):
    try:
        list(yaml.parse(text.lstrip("\ufeff"), Loader=yaml.BaseLoader))
        return True
    except yaml.YAMLError:
        return False


def main():
    out_dir, count = sys.argv[1], int(sys.argv[2])
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    os.makedirs(out_dir, exist_ok=True)
    for n in range(count):
        while True:
            lines = sequence_doc(rng) if rng.random() < 0.2 else mapping_doc(rng)
            text = render(rng, lines)
            if yaml is None or is_valid(text):
                break
        with open(os.path.join(out_dir, f"case{n:05d}.yaml"), "w", encoding="utf-8", newline="") as f:
            f.write(text)


if __name__ == "__main__":
    main()
