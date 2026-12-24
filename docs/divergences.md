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
