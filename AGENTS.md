## What byamllint is

A YAML linter that reads yamllint's configs and `# yamllint` comments and reports the same
problems, but sides with the YAML 1.2.2 spec where yamllint (via PyYAML) does not.

- **The spec decides parsing:** what is valid YAML, what a scalar means, where a syntax error
  is. The references are the YAML 1.2.2 spec and the yaml-test-suite, never PyYAML's behavior.
- **yamllint decides everything the spec doesn't:** rule semantics, message wording, config
  format and discovery, disable comments, output formats, exit codes.
- **Report every problem.** Never hide one to match yamllint's output count.
- **Record every divergence from yamllint** in `docs/divergences.md`, with an example and the
  reason (spec section, or yamllint bug). An undocumented difference is a bug.
- **Config files** are read as YAML 1.2, except that options expecting a boolean also accept
  `yes`/`no`/`on`/`off` (any case yamllint accepts), so existing yamllint configs keep working.
- **Rules about YAML 1.1 readers** (`truthy`, `octal-values`) still flag 1.1-ambiguous values
  like `yes` and `0755`; warning about those readers is their purpose.

## References

- yamllint 1.38.0 shows yamllint's behavior. Use only its documentation and observed output. 
  Never copy its code or translate its tests.
- Blood's `pkg/yaml` targets YAML 1.2.2: use it to cross-check parse results. It lacks
  comments and indicator positions, so it cannot drive the rules.

## Behavior to keep

- Columns and lengths count Unicode characters, not bytes. A byte order mark is not text.
  UTF-16 and UTF-32 input is converted to UTF-8 first (`source.blood`).
- Problems come out in the order their tokens, comments and lines are processed; within a
  line, token and comment problems come before line-rule problems, each group in config order.
- Config merging follows yamllint: re-enabling a base rule keeps its level and options, and
  `yaml-files` is not inherited through `extends`.

## Finish gate

1. `blood check && blood lint && blood test`, then `blood build -o byamllint`.
2. Line-rule parity with yamllint must stay exact:
   PY=$(head -1 "$(command -v yamllint)" | cut -c3-)
   $PY -I tools/parity/gen_line_cases.py /tmp/cases 3000 1
   tools/parity/compare.sh ./byamllint '<config>' /tmp/cases/*.yaml   # prints nothing
3. The parser must pass the whole yaml-test-suite (a `data-*` branch checkout of
   github.com/yaml/yaml-test-suite):
   blood build byamllint.events.main -o /tmp/yts-events
   tools/yts/run.sh /tmp/yts-events <suite data dir>   # ends with "failed 0"
4. When a test expectation is in doubt, run yamllint on the input. Where the spec doesn't
   decide, yamllint's output is the answer.


## Blood traps hit here

- Every call that can fail needs `?`, `f() catch { E { .. } => ... }` (no `try` before
  `catch`), or `(try f()).ok()` to get an `Option`. `str.find` and `checked_*` fail; they
  don't return `Option`.
- A read parameter cannot end up in a returned value: take it as `move x: T`, or `.clone()` it.
- A bare literal needs a type from its context: write `y == (if x { 1 } else { 0 })` with the
  typed operand on the left, or annotate (`untyped_literal`).
- Look up APIs with `blood map --sig 'std.sys.Fs.*'`. Dependency sources are in `.blood/pkgs/`.
- Tests go in `*_tests.blood`. Tests that touch files use `provide { std.sys.MemFs }`.
- `sed` is GNU sed: `sed -i 's/…/…/'`, not `sed -i ''`.
- Structs clone automatically by their fields; `@derive(Clone)` is refused.
- `std.text.Char` is a refined `u32`: use it as one (`let c: u32 = d.c`); there is no `.to_u32()`.
- `std.SecureMap` needs `std.sys.Random` and can fail, so pure code sorts instead of hashing
  untrusted keys.
- `byamllint.events.main --tokens < file` prints the scanner's tokens and comments, to see
  what the rules see.

## Layout

| File | Contents |
|---|---|
| `problem.blood` | `Problem`, `Level` |
| `source.blood` | encoding detection (UTF-8/16/32, YAML 1.2.2 §5.2) and decoding to UTF-8, line splitting, character columns |
| `cval.blood` | config values loaded from YAML |
| `rules.blood` | option schema of all 23 yamllint rules |
| `config.blood` | load, `extends`, merge, validate, ignore patterns |
| `scanner.blood` | YAML 1.2.2 scanner: libyaml-style tokens with positions, comments |
| `scalar.blood` | scalar values from token spans (folding, escapes, chomping) |
| `parser.blood` | events from tokens, syntax errors |
| `directives.blood` | `# yamllint disable` / `enable` / `disable-line` |
| `token_rules.blood` | token and comment rules |
| `structure_rules.blood` | `indentation`, `key-duplicates`, `key-ordering`: one walk over the block and flow structure |
| `line_rules.blood` | the five line rules |
| `linter.blood` | runs the rules over a buffer |
| `format.blood` | output formats |
| `main.blood` | CLI, file walk, config discovery; files are linted in parallel (`std.tasks.par_map` in `run`, which needs `std.tasks.Tasks`; `main` provides `PoolTasks`), output in file order |
| `events_main.blood` | `byamllint.events.main`: prints events in yaml-test-suite format, or tokens with `--tokens` |
| `tools/parity/` | random-input comparison with yamllint (`gen_line_cases.py`, `gen_token_cases.py`, `gen_indent_cases.py`) |
| `tools/yts/` | runs the parser against the yaml-test-suite |