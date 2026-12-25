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

## Input encodings

Both tools read UTF-8, UTF-16 and UTF-32, found by a byte order mark or by where the zero bytes
of the first character fall (YAML 1.2.2 §5.2).

| Case | yamllint | byamllint | Why |
|---|---|---|---|
| `YAMLLINT_FILE_ENCODING` set | decodes every file with that encoding, with a warning that the variable is a temporary workaround | ignored | The spec's detection covers every encoding YAML allows. yamllint calls the variable temporary. |
| A file that cannot be decoded (invalid UTF-8, a UTF-16 file cut inside a character, an unpaired surrogate) | crashes with a Python traceback | `FILE: input is not valid UTF-8` (or UTF-16/32, with the reason), exit status 255 | Both stop the run; byamllint says why. |

## Syntax

byamllint parses YAML 1.2.2 with its own scanner and parser, checked against all 402 cases of
the [yaml-test-suite](https://github.com/yaml/yaml-test-suite) (data-2022-01-17). yamllint
uses PyYAML, a YAML 1.1 parser with its own departures from the spec. On 14,461 public files
(Kubernetes examples and docs, Helm charts, Ansible, GitHub workflows, Home Assistant) yamllint
rejects 6,440 and byamllint 6,446, almost all of them Helm templates. Both reject 6,437, at
the same position in 6,046. They differ on inputs like these:

| Input | yamllint (PyYAML) | byamllint | Why |
|---|---|---|---|
| `{ "a"`↵`  : b }` | syntax error | valid | YAML 1.2.2 §7.4: an implicit key in a flow mapping may span lines. |
| `a`↵`...`↵`b` | syntax error | two documents | YAML 1.2.2 §9.1: a bare document may follow `...`. |
| `key: *a:b` | syntax error | alias of anchor `a:b` | YAML 1.2.2 §6.9.2: `:` is an anchor-name character. |
| `-`⇥`- a` (tab) | valid | syntax error | YAML 1.2.2 §6.1: indentation is spaces only, also for compact collections. |
| `a: [1,`↵`2]` | valid | syntax error | YAML 1.2.2 §7.1: flow lines must be indented past the enclosing block collection. |
| `%YAML 1.2`↵`%YAML 1.2`↵`---` | valid | syntax error | YAML 1.2.2 §6.8.1: one `%YAML` directive per document. |

Syntax error messages are byamllint's own wording, not PyYAML's.

In input that both reject, the position can differ. In the corpus that happened in 391 files,
all Helm templates, and byamllint's error came first in 390. A line such as `{{ toYaml .x }}`
in a block mapping is a flow mapping used as a key, and it needs a `:` on the same line.
byamllint reports the line where that `:` is missing. PyYAML reports the next line.

## Problems around a syntax error

yamllint drops other problems on a syntax error's line, and the first problem after the error
when its column is at or after the error's. byamllint reports every problem; the syntax error
is placed among them by line and column.

How far each rule gets in a file with a syntax error:

| Rules | yamllint | byamllint | Why |
|---|---|---|---|
| Line rules | every line | every line | Lines don't depend on the syntax. |
| Token and comment rules | up to PyYAML's scanner error, minus the last tokens before it | up to the scanner error | PyYAML reads tokens ahead, and the tokens still in that read-ahead are lost when it fails. yamllint misses problems in them, such as `braces` on the line before the error, or an empty value before a line that closes the mapping. Tokens of a key that never got its `:` come after the error position, so byamllint drops them. |
| `indentation`, `key-duplicates`, `key-ordering` | continue past a parser error, or report `cannot infer indentation: unexpected token` where they lose track | stop at the first syntax error | Past a syntax error the document has no structure to check, so problems there would be guesses. |

## `line-length` with `allow-non-breakable-inline-mappings`

The line is scanned on its own, as yamllint does. A value written as an alias whose name
contains `:` (`key: *http://x`) is an alias in YAML 1.2.2, so the line is not allowed;
PyYAML fails to scan it.

## Token and comment rules

| Case | yamllint | byamllint | Why |
|---|---|---|---|
| `quoted-strings` on `a: &x foo` | not checked | `string value is not quoted` | An anchored scalar is still a string value; yamllint skips scalars after an anchor. |
| `quoted-strings` on plain `08`, `1e5`, `+.5` | `string value is not quoted` | not reported | They are numbers under the YAML 1.2 core schema. A plain value counts as a string only if YAML 1.2 and, without `%YAML 1.2`, YAML 1.1 readers both read it as one. |
| `quoted-strings: {required: only-when-needed}` on `"08"`, `"1e5"` | `redundantly quoted` | not reported | Without the quotes a YAML 1.2 reader gets a number. Quotes are needed if either reader would read the plain value as a non-string (only YAML 1.2 under `%YAML 1.2`). |
| `truthy` on `yes` in a document after one with `%YAML 1.2`, with no `...` between them | not reported | reported | YAML 1.2.2 §6.8: a directive applies to the next document only. yamllint keeps 1.2 until a `...`. |
| `document-end` in a file without a final line break | reported on the line before the last | reported on the last line | yamllint is off by one there; with a final line break it reports the last line too. |
| Comments after a block scalar header (`key: \| # c`) or right after its content | not checked | checked by `comments` and `comments-indentation` | yamllint does not see comments inside a block scalar token's span. |
| `comments` on an inline comment on the last line, without a final line break (`a: b # c`) | not checked | checked | yamllint skips it; with a final line break it checks it too. |

## Structure rules

| Case | yamllint | byamllint | Why |
|---|---|---|---|
| `key-duplicates` / `key-ordering` on an anchored key (`&k b: 2` after `b: 1`) | not checked | checked | An anchor does not change a key: both are the same key. Tagged keys stay unchecked, as a tag can change what a key is. |
| `key-duplicates` on two quoted `"<<"` keys | not reported (treated as merge keys) | reported | Only a plain `<<` is a merge key; a quoted one is an ordinary string key. |
| `key-ordering` with a `locale` other than C/POSIX | the operating system's collation (`strcoll`) | keys compared in lower case with the accents of Latin letters removed | Blood has no locale collation. The approximation is ryl's; it matches yamllint where collation folds case and accents, and differs where it does more (for example ignoring punctuation). |
| `indentation` of flow lines not indented past their block parent | checked | a syntax error | See "Syntax": YAML 1.2.2 requires flow continuation lines to be indented. |

## Crashes

With `key-ordering` enabled, yamllint 1.38.0 crashes (`IndexError: pop from empty list` in
`key_ordering.py`) on a `}` that closes a flow sequence, as in `["x" }]`. Helm templates hit
this with a template inside a quoted list item. The crash stops the whole run, so the files
after it go unchecked. byamllint reports the syntax error and goes on.
