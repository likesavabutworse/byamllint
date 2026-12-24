# Where byamllint differs from yamllint

byamllint follows the YAML 1.2.2 spec where yamllint (through PyYAML) does not. Every
difference is listed here with an example and the reason. A difference missing from this list
is a bug.

## Configuration files

Configuration files are read as YAML 1.2 (core schema). yamllint reads them as YAML 1.1.

| Config value | yamllint | byamllint | Why |
|---|---|---|---|
| `allow-non-breakable-words: no` | `false` | `false` | An option that expects a boolean also accepts `yes`/`no`/`on`/`off` (YAML 1.1 words), so existing configs keep working. |
| `trailing-spaces: off` | rule disabled | rule disabled | A whole rule accepts `false`, so the same exception applies. |
| `allowed-values: [yes, no]` (truthy) | refused: the items are booleans | accepted: the items are the strings `yes` and `no` | Outside boolean options, `yes` is text in YAML 1.2. |
| `max: yes` | accepted as `1` (a Python bool is an int) | refused: `should be int` | `max` expects an integer, and `yes` is text in YAML 1.2. |
| `max: 010` | `8` (octal) | `10` | YAML 1.2.2 §10.3.2: digits with a leading zero are decimal. |
| `max: 1_000` | `1000` | refused: `should be int` | YAML 1.2 has no `_` separators. |
| `max: 0b101` | `5` | refused: `should be int` | YAML 1.2 has no binary integers. |
| `level: off` | refused | refused | `level` takes a string, and `off` is text in YAML 1.2. The message is the same. |

## Syntax

byamllint parses YAML 1.2.2 with its own scanner and parser, checked against all 402 cases of
the [yaml-test-suite](https://github.com/yaml/yaml-test-suite) (data-2022-01-17). yamllint
uses PyYAML, a YAML 1.1 parser with its own departures from the spec. On 1,610 real-world
files both found the same 49 syntax errors at the same positions; they differ on inputs like
these:

| Input | yamllint (PyYAML) | byamllint | Why |
|---|---|---|---|
| `{ "a"`↵`  : b }` | syntax error | valid | YAML 1.2.2 §7.4: an implicit key in a flow mapping may span lines. |
| `a`↵`...`↵`b` | syntax error | two documents | YAML 1.2.2 §9.1: a bare document may follow `...`. |
| `key: *a:b` | syntax error | alias of anchor `a:b` | YAML 1.2.2 §6.9.2: `:` is an anchor-name character. |
| `-`⇥`- a` (tab) | valid | syntax error | YAML 1.2.2 §6.1: indentation is spaces only, also for compact collections. |
| `a: [1,`↵`2]` | valid | syntax error | YAML 1.2.2 §7.1: flow lines must be indented past the enclosing block collection. |
| `%YAML 1.2`↵`%YAML 1.2`↵`---` | valid | syntax error | YAML 1.2.2 §6.8.1: one `%YAML` directive per document. |

Syntax error messages are byamllint's own wording, not PyYAML's.

## Problems around a syntax error

yamllint drops other problems on a syntax error's line, and the first problem after the error
when its column is at or after the error's. byamllint reports every problem; the syntax error
is placed among them by line and column.

## `line-length` with `allow-non-breakable-inline-mappings`

The line is scanned on its own, as yamllint does. A value written as an alias whose name
contains `:` (`key: *http://x`) is an alias in YAML 1.2.2, so the line is not allowed;
PyYAML fails to scan it.
