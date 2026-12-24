"""Generates random YAML for comparing the token and comment rules with yamllint.

The files mix block and flow collections with random spacing around indicators, comments in
and out of place, anchors and aliases, tags, quoted and special scalars, and document
markers. With PyYAML available (run with yamllint's Python), only files it parses are kept,
so differences come from the rules rather than from parser divergences.

usage: gen_token_cases.py OUTDIR COUNT SEED
"""
import os
import random
import sys

try:
    import yaml
except ImportError:
    yaml = None

SCALARS = [
    "a", "b", "foo", "bar baz", "x-y", "-x", "http://e.com/p", "yes", "no", "on", "Off", "True",
    "false", "TRUE", "null", "~", "010", "0o17", "08", "0x1F", "1_000", "12", "-3", "1.5", ".5",
    "+.5", "1e5", "1.0e-3", ".inf", "-.Inf", ".nan", ".NaN", "2001-12-14", "1:30", "<<", "=",
    "'q'", "'it''s'", '"d"', '"e\\tf"', '"a: b"', "'# x'", '""', "''", '"yes"', "'010'",
    '"1e5"', "'x y'", '"-x"', "'@x'", '"x "', "!!str s", "!!int 3", "!custom v", "!!bool yes",
]
KEYS = ["k", "key", "a b", '"qk"', "'sk'", "yes", "on", "010", "1", ".5", "x-y"]


def sp(r, lo=0, hi=3):
    return " " * r.randint(lo, hi)


def scalar(r):
    return r.choice(SCALARS)


def flow(r, depth):
    if depth > 2 or r.random() < 0.5:
        return scalar(r) if not scalar(r).startswith("!") else "v"
    if r.random() < 0.5:
        items = [flow(r, depth + 1) for _ in range(r.randint(0, 3))]
        if not items:
            return "[" + sp(r, 0, 2) + "]"
        inner = ""
        for i, it in enumerate(items):
            if i:
                inner += sp(r, 0, 1) + "," + sp(r, 0, 2)
            inner += it
        if r.random() < 0.1:
            inner += ","
        return "[" + sp(r, 0, 2) + inner + sp(r, 0, 2) + "]"
    pairs = []
    for _ in range(r.randint(0, 3)):
        k = r.choice(["a", "b", "c", '"d"'])
        v = "" if r.random() < 0.15 else flow(r, depth + 1)
        pairs.append(k + sp(r, 0, 1) + ":" + (sp(r, 1, 2) + v if v else sp(r, 0, 1)))
    if not pairs:
        return "{" + sp(r, 0, 2) + "}"
    inner = ""
    for i, p in enumerate(pairs):
        if i:
            inner += sp(r, 0, 1) + "," + sp(r, 0, 2)
        inner += p
    return "{" + sp(r, 0, 2) + inner + sp(r, 0, 2) + "}"


def comment(r):
    return r.choice(["# c", "#c", "## c", "#", "#!x", "# yamllint x", "#\tt"])


def maybe_inline_comment(r):
    if r.random() < 0.2:
        return sp(r, 0, 3) + " " + comment(r) if r.random() < 0.7 else " " + comment(r)
    return ""


def props(r, anchors):
    out = ""
    if r.random() < 0.15:
        name = r.choice(["a", "b", "c"])
        anchors.append(name)
        out += "&" + name + " "
    return out


def value(r, anchors):
    x = r.random()
    if x < 0.08 and anchors:
        return "*" + r.choice(anchors + ["zz"])
    if x < 0.15:
        return ""
    if x < 0.35:
        return flow(r, 0)
    return props(r, anchors) + scalar(r)


def block(r, indent, depth, lines, anchors):
    kind = r.choice(["map", "map", "seq"])
    for _ in range(r.randint(1, 4)):
        pad = " " * indent
        if r.random() < 0.12:
            lines.append(" " * r.choice([indent, max(indent - 2, 0), indent + 2, 0]) + comment(r))
        if kind == "map":
            k = r.choice(KEYS)
            if depth < 3 and r.random() < 0.3:
                lines.append(pad + k + sp(r, 0, 1) + ":" + maybe_inline_comment(r))
                block(r, indent + r.choice([2, 2, 4]), depth + 1, lines, anchors)
            else:
                v = value(r, anchors)
                colon = sp(r, 0, 1) + ":" + (sp(r, 1, 3) + v if v else sp(r, 0, 1))
                lines.append(pad + k + colon + maybe_inline_comment(r))
        else:
            if depth < 3 and r.random() < 0.25:
                lines.append(pad + "-" + maybe_inline_comment(r))
                block(r, indent + 2, depth + 1, lines, anchors)
            else:
                v = value(r, anchors)
                lines.append(pad + "-" + (sp(r, 1, 3) + v if v else "") + maybe_inline_comment(r))


def document(r):
    lines = []
    anchors = []
    if r.random() < 0.2:
        lines.append(comment(r))
    block(r, 0, 0, lines, anchors)
    return lines


def make(r):
    out = []
    if r.random() < 0.1:
        out.append(r.choice(["%YAML 1.2", "%YAML 1.1"]))
        out.append("---")
    elif r.random() < 0.5:
        out.append("---")
    for d in range(r.randint(1, 2)):
        if d:
            if r.random() < 0.5:
                out.append("...")
            out.append("---")
        out.extend(document(r))
    if r.random() < 0.3:
        out.append("...")
    return "\n".join(out) + "\n"


def main():
    outdir, count, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    os.makedirs(outdir, exist_ok=True)
    r = random.Random(seed)
    made = 0
    tries = 0
    while made < count and tries < count * 20:
        tries += 1
        text = make(r)
        if yaml is not None:
            try:
                list(yaml.safe_load_all(text))
            except Exception:
                continue
        with open(os.path.join(outdir, "t%05d.yaml" % made), "w") as f:
            f.write(text)
        made += 1
    print("generated", made, "of", tries, "tries")


main()
