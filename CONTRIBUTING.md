# Contributing

Changes go to `develop`. `master` tracks stable releases. A useful report
or patch includes a small reproducible input, the observed output and the
expected result.

<!-- ppt-begin: reporting -->
## Reporting bugs

Search the [existing issues](https://github.com/wolph/mt940/issues) first, then open
a [new issue](https://github.com/wolph/mt940/issues/new/choose) with the bug report
form. It asks for a reproduction, the real output and your versions, because
those are needed to find the cause.

Report a vulnerability privately instead, as described in
[SECURITY.md](https://github.com/wolph/mt940/blob/develop/SECURITY.md).
<!-- ppt-end: reporting -->

## Report a parsing problem

Open an issue at <https://github.com/WoLpH/mt940/issues> with Python and package
versions, the operating system, source encoding, selected `Options` and any
custom tags or processors. Explain which field is wrong and why the source
requires a different result.

Reduce the input to synthetic data before sharing it. Preserve significant
line breaks, tag order, field lengths and separators, but remove account
numbers, customer names and bank references. Attach the complete traceback
when parsing raises. For incorrect output, show the smallest relevant field
comparison. A bank name alone does not identify an export format.

## Setting up

Install Python 3.12 and uv, then clone the development branch:

```console
git clone --branch develop https://github.com/WoLpH/mt940.git
cd mt940
uv sync --python 3.12
uv run lefthook install
git switch -c feature/describe-the-change
```

For a contribution from a fork, use your fork's clone URL. Keep `develop` as
the pull request target. The runtime minimum is Python 3.10. Python 3.12 is
used for contributor tools and documentation because the documentation stack
has a newer interpreter requirement.

## Reproduce before changing behaviour

Write a focused test that fails for the reported behaviour. For bank format
changes, add a small `.sta` fixture and review its expected output. The fixture
suite runs default options and `Options.all()` separately, so a fix cannot
silently change compatibility output without a visible expectation change.

Keep tag and processor customisation local to the test. Built-in tag instances
and default callback lists are shared. Use a tag subclass and a replacement
processor list instead of modifying those shared objects. Do not use a global
balance-scope change to make one fixture pass.

## Running the tests

Run focused checks while working:

```console
uv run pytest --no-cov mt940_tests/test_parse.py
uv run tox -e py312
uv run tox -m check
uv run tox -e docs
```

`--no-cov` is useful for a deliberately narrow test run. The full suite still
needs its coverage gate. Before submitting, run the complete matrix:

```console
uv run tox
```

Check that Python 3.10 through 3.15 actually ran. Tox can skip a missing
interpreter. A locally successful command with skipped interpreters
does not establish the whole supported matrix.

## Tests, tools and documentation

The suite includes bank fixtures, issue regressions, model and processor tests,
doctests, runnable examples and a test of the README's primary Python snippet.
Combined branch coverage is required to reach 100%. Strict expected failures
record known limitations and become failures if their behaviour changes.

Five type checkers run: mypy, basedpyright, pyright, pyrefly and ty. Ruff checks
every enabled rule and verifies formatting. The commit hook handles Python
formatting. Additional gates check spelling, TOML, repository configuration,
GitHub Actions security and installed dependencies.

For documentation changes, run `uv run tox -e docs`. It tests examples,
checks the symbol inventory, executes doctests, builds strict HTML and checks
rendered symbols and local links. `uv run tox -e docs-linkcheck` checks remote
links and requires network access. `uv run tox -e docs-formats` builds EPUB,
LaTeX and PDF with Tectonic available on `PATH`. On macOS, install Tectonic
with `brew install tectonic`.

The Testing and Documentation guides in the built documentation describe
fixture layout, coverage, output recording and all documentation checks.
The published documentation is at <https://mt940.readthedocs.io/>.

## Prepare the pull request

Keep the change scoped to the reproduced problem. Describe the trigger and the
resulting behaviour, include the relevant tests and update the user guide or
API docstring when an interface changes. Add explicit type annotations to new
variables and signatures. Use decimal strings or `Decimal` for money.

Review `git diff` before staging named files. Generated API pages come from
source docstrings and documentation tooling. Do not hand-edit them. When adding
or removing package symbols, review `docs/inventory.json` and map the symbols
to the appropriate guides as part of the same change.

Write documentation with British spelling and ASCII punctuation. README images
use absolute URLs. Use synthetic examples, include their tested source files
in Sphinx and regenerate displayed output by executing the examples. Do not
change a recorded output line by hand to match an explanation.

Before submission, confirm the full CI result and inspect all required matrix
jobs. Report any check you could not run, including missing interpreters or
external tools. Release work has additional verification described in the
release guide. A contributor patch does not publish a release.

<!-- ppt-begin: formatting -->
## Automatic formatting

You don't have to spend time on formatting. On a pull request the autofix.ci
app applies the fixes Ruff can make and commits them to your branch, also when
you work from a fork. What Ruff can't fix still fails the lint check and needs
your attention.

Apply the same fixes locally with:

```console
uvx --with tox-uv tox -e ruff-fix
```
<!-- ppt-end: formatting -->

<!-- ppt-begin: ai-use -->
## AI use

You can use AI tools, as long as you have read and understood every change you
submit and answer review questions yourself. Say in one sentence which tool you
used, what it did and what you checked. Pull requests and issues that an agent
submits on its own aren't accepted.

The full text is in
[AI_POLICY.md](https://github.com/wolph/mt940/blob/develop/AI_POLICY.md).
<!-- ppt-end: ai-use -->

<!-- ppt-begin: pull-requests -->
## Pull requests

1. Create your branch from `develop` and open the pull request against
   `develop`.
2. Keep it to one change. For a new feature or a change in behaviour, open an
   issue first so the design can be discussed before you write the code.
3. Add tests, and update the documentation if the behaviour changes. A bug fix
   comes with a test that fails without the fix.
4. Run the tests locally and list the commands in the pull request.

If a question about your pull request stays open for 14 days, it closes
automatically. Leave a comment when you have time to continue, and it can be
reopened.
<!-- ppt-end: pull-requests -->
