"""Generates random YAML for comparing indentation, key-duplicates and key-ordering with yamllint.

Each nesting level picks its own indentation step (sometimes 0 for a sequence under a key),
and values are block mappings and sequences (compact or on their own line), flow collections
that span lines at varied indentation, explicit keys, and multi-line plain, quoted and block
scalars. Keys repeat and come in and out of order. With PyYAML available (run with yamllint's
Python), only files it parses are kept.

usage: gen_indent_cases.py OUTDIR COUNT SEED
"""
import os
import random
import sys

try:
    import yaml
except ImportError:
    yaml = None

KEYS = ["a", "b", "c", "d", "B", "aa", "ab", "x y", '"a"', "'b'", "<<", "1", '"1"', "z", "Zz", "é", "e"]
WORDS = ["v", "foo", "bar baz", "1", "yes", "x-y"]


def step(r):
    return r.choice([1, 2, 2, 2, 3, 4, 4, 5])


def word(r):
    return r.choice(WORDS)


def flow(r, line_indent, depth):
    """A flow collection, possibly over several lines."""
    items = [word(r) if depth > 1 or r.random() < 0.6 else flow(r, line_indent, depth + 1)
             for _ in range(r.randint(0, 3))]
    mapping = r.random() < 0.4
    if mapping:
        items = ["%s: %s" % (r.choice(["a", "b", "c", "a"]), it) for it in items]
    o, c = ("{", "}") if mapping else ("[", "]")
    if r.random() < 0.5 or not items:
        return o + ", ".join(items) + c
    # Over several lines; continuation lines stay deeper than the enclosing block.
    inner = line_indent + r.choice([1, 2, 2, 4])
    out = o
    if r.random() < 0.5:
        out += "\n" + " " * inner + items[0]
    else:
        out += items[0]
        inner = r.choice([inner, line_indent + 1 + len(o)])
    for it in items[1:]:
        out += ",\n" + " " * inner + it
    if r.random() < 0.5:
        out += "\n" + " " * (line_indent + r.choice([1, 2])) + c
    else:
        out += c
    return out


def multiline_scalar(r, col, indent):
    """A plain, quoted or block scalar starting at column `col` of a line indented `indent`."""
    kind = r.choice(["plain", "double", "single", "literal", "folded"])
    lines = [word(r).replace(":", "") for _ in range(r.randint(2, 3))]
    if kind in ("literal", "folded"):
        content = indent + r.choice([1, 2, 2, 4])
        body = []
        for ln in lines:
            extra = r.choice([0, 0, 0, 2])
            body.append(" " * (content + extra) + ln)
            if r.random() < 0.2:
                body.append("")
        return ("|" if kind == "literal" else ">") + r.choice(["", "-", "+"]) + "\n" + "\n".join(body)
    deeper = indent + r.choice([1, 2, 3, 4])
    cont = [" " * r.choice([deeper, col, col + 1, deeper + 2]) + ln for ln in lines[1:]]
    first = lines[0]
    if kind == "plain":
        return first + "\n" + "\n".join(cont)
    q = '"' if kind == "double" else "'"
    return q + first + "\n" + "\n".join(cont) + q


def node(r, indent, depth, lines, prefix):
    """Appends a value: `prefix` is the text before it on its first line (a key or `- `)."""
    choice = r.random()
    if depth > 3 or choice < 0.3:
        lines.append(prefix + (" " if prefix.endswith(":") else "") + word(r))
    elif choice < 0.4:
        lines.append(prefix + (" " if prefix.endswith(":") else "") + flow(r, indent, 0))
    elif choice < 0.5:
        col = len(prefix) + 1
        lines.append(prefix + (" " if prefix.endswith(":") else "") + multiline_scalar(r, col, indent))
    elif choice < 0.75:
        # A block mapping below.
        if prefix.endswith("- ") and r.random() < 0.5:
            mapping(r, len(prefix), depth + 1, lines, first_prefix=prefix)
        else:
            lines.append(prefix.rstrip())
            mapping(r, indent + step(r), depth + 1, lines)
    else:
        # A block sequence below; under a key, sometimes not indented.
        if prefix.endswith(":"):
            lines.append(prefix)
            sequence(r, indent + r.choice([0, 0, step(r)]), depth + 1, lines)
        else:
            lines.append(prefix.rstrip())
            sequence(r, indent + step(r), depth + 1, lines)


def mapping(r, indent, depth, lines, first_prefix=None):
    keys = [r.choice(KEYS) for _ in range(r.randint(1, 4))]
    if r.random() < 0.5:
        keys.sort()
    for i, k in enumerate(keys):
        lead = first_prefix if (i == 0 and first_prefix) else " " * indent
        if r.random() < 0.1:
            lines.append(lead + "? " + k)
            node(r, indent, depth, lines, " " * indent + ":")
        else:
            node(r, indent, depth, lines, lead + k + ":")


def sequence(r, indent, depth, lines):
    for _ in range(r.randint(1, 3)):
        node(r, indent + 2, depth, lines, " " * indent + "- ")


def make(r):
    lines = []
    for d in range(r.randint(1, 2)):
        if d:
            lines.append("---")
        if r.random() < 0.8:
            mapping(r, 0, 0, lines)
        else:
            sequence(r, 0, 0, lines)
    return "\n".join(lines) + "\n"


def main():
    outdir, count, seed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    os.makedirs(outdir, exist_ok=True)
    r = random.Random(seed)
    made = 0
    tries = 0
    while made < count and tries < count * 50:
        tries += 1
        text = make(r)
        if yaml is not None:
            try:
                list(yaml.safe_load_all(text))
            except Exception:
                continue
        with open(os.path.join(outdir, "i%05d.yaml" % made), "w") as f:
            f.write(text)
        made += 1
    print("generated", made, "of", tries, "tries")


main()
