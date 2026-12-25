# byamllint

A YAML linter written in [Blood](https://github.com/anomalyco/blood) that reads
[yamllint](https://github.com/adrienverge/yamllint)'s command line, configuration files and
`# yamllint` comments, and reports the same kinds of problems with the same messages, in the
same order, and with the same exit codes. Syntax errors are worded byamllint's own way.

Where yamllint (through PyYAML, a YAML 1.1 parser) and the YAML 1.2.2 spec disagree,
byamllint follows the spec: what is valid YAML, what a value means and where a syntax error is
are decided by the spec and the [yaml-test-suite](https://github.com/yaml/yaml-test-suite).
yamllint decides everything the spec does not. Every difference is listed in
[docs/divergences.md](docs/divergences.md).

## Status

| Area | State |
|---|---|
| Command line (`-c`, `-d`, `-f`, `-s`, `--no-warnings`, `--list-files`, `-`, bundled flags) | done |
| Config: presets `default`/`relaxed`, `extends` (preset or file), merge rules, validation messages, `ignore`, `ignore-from-file`, `yaml-files`, per-rule `ignore` | done |
| Config files read as YAML 1.2; boolean options also accept `yes`/`no`/`on`/`off` | done |
| Config discovery: `.yamllint*` up to `$HOME`, `YAMLLINT_CONFIG_FILE`, `XDG_CONFIG_HOME`, `~/.config/yamllint/config` | done |
| Output formats: `standard`, `colored`, `parsable`, `github`, `auto` | done |
| YAML 1.2.2 scanner and parser (all 402 yaml-test-suite cases pass) | done |
| Syntax errors | done |
| `# yamllint disable` / `enable` / `disable-line` / `disable-file` comments | done |
| Line rules: `line-length`, `trailing-spaces`, `empty-lines`, `new-line-at-end-of-file`, `new-lines` | done |
| Token and comment rules: `anchors`, `braces`, `brackets`, `colons`, `commas`, `comments`, `comments-indentation`, `document-end`, `document-start`, `empty-values`, `float-values`, `hyphens`, `octal-values`, `quoted-strings`, `truthy` | done |
| Structure rules: `indentation`, `key-duplicates`, `key-ordering` (with the global `locale` approximated) | done |
| Input encodings: UTF-8, UTF-16 and UTF-32, found by byte order mark or by the zero bytes of the first character | done |
| Files linted in parallel, output in file order (`BLOOD_THREADS=1` for one thread) | done |

## Build and test

```sh
blood test                    # unit tests
blood check && blood lint     # before finishing a change
blood build -o byamllint      # the binary
```

## Checking against references

**The parser** runs against the yaml-test-suite through a second program that prints events in
the suite's format:

```sh
git clone --branch data-2022-01-17 https://github.com/yaml/yaml-test-suite /tmp/yts
blood build byamllint.events.main -o /tmp/yts-events
tools/yts/run.sh /tmp/yts-events /tmp/yts      # ends with "failed 0"
```

**The rules** are compared with yamllint on generated input, where the spec has no say and
yamllint's output is the answer:

```sh
PY=$(head -1 "$(command -v yamllint)" | cut -c3-)  # yamllint's own Python, which has PyYAML
$PY -I tools/parity/gen_line_cases.py /tmp/cases 3000 1
tools/parity/compare.sh ./byamllint 'rules: {line-length: enable, trailing-spaces: enable}' /tmp/cases/*.yaml
```

`tools/parity/gen_token_cases.py` generates input for the token and comment rules the same
way (flow collections, comments, anchors, tags, quoting, special values, document markers), and
`tools/parity/gen_indent_cases.py` for the structure rules (varied indentation widths, indented
and unindented sequences, multi-line flows and scalars, repeated and unordered keys).
The generators keep only inputs PyYAML parses, so differences come from the rules, not from
parser divergences; the remaining ones are listed in docs/divergences.md.

**Real files**: both tools were run over 14,461 public YAML files (Kubernetes examples and
docs, Helm charts, Ansible, GitHub workflows, Home Assistant) with the `default` and `relaxed`
presets and with every rule enabled. Every remaining difference is a case listed in
docs/divergences.md.