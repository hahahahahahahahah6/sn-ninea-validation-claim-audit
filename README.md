# Senegal NINEA claim audit

This tool compares selected documentation statements about Senegal's enterprise tax identifier with static Python call evidence. It does not execute the inspected project or establish ownership of an identifier. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m sn_ninea_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.sn.ninea` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate ninea number
no ninea validation
documented-sn-ninea-validation-claim-false
documented-no-sn-ninea-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, NINEA means Numero d'Identification Nationale des Entreprises et Associations. The base has seven digits, with nine also accepted, and may be followed by a three-character COFI code. After compaction, a length over nine splits the final three characters as COFI. Checks run in order: length, digit format, COFI component, then checksum. The base is padded to nine digits and weighted alternately 1 and 2; the sum must be divisible by ten. COFI starts with 0, 1 or 2, followed by a letter from ABCDEFGHJKLMNPQRSTUVWZ and a digit. Compaction removes spaces, hyphens, slashes and commas, uppercases and strips the ends. Formatting leaves bare seven- and nine-character values unchanged and otherwise separates the final three characters with a space, without judging validity. The module exposes `validate`, `is_valid`, `compact`, `clean` and `format`, but neither `calc_check_digit` nor a public `checksum`. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
