# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

pdoc generates API documentation by importing Python modules and rendering their docstrings and type annotations to HTML. This repository, `medecau/pdoc`, is a maintained fork of `mitmproxy/pdoc`, used as a dependency in other projects.

## Fork policy

Decided by the maintainer, 2026-12-28:

- Most upstream changes are pulled in. On top of them the fork carries a few patches for the maintainer's own preferences.
- The fork is never published to PyPI. Other projects install it from its git URL.
- Versions are CalVer, `YYYY.M.N`: no leading zeros, and N starts at 0 each month. The version is `__version__` in `pdoc/__init__.py`; the matching tag is `v<version>`. Set a new one when pushing changes to the package.

What follows from that:

- Keep each patch small and in its own commit, since every changed line can conflict with a later merge. List it under "Differences from upstream" in `README.md`, and remove the entry when upstream makes the patch unnecessary.
- Keep the package name, import name, and public API compatible with upstream.
- Do not rebase or force-push `main`: lockfiles in other projects point at its commits.
- Leave `CHANGELOG.md` and the website sources in `docs/` as upstream has them.
- The project's website is https://medecau.github.io/pdoc/pdoc.html, also in the footer of generated pages. Link to pdoc.dev only for what the fork does not publish (the demos, logo, and favicon) or when referring to upstream itself. Convert new pdoc.dev links after a merge.

To pull in upstream changes (add the remote once with `git remote add --no-tags upstream https://github.com/mitmproxy/pdoc.git`):

```shell
git fetch upstream main                    # always name the branch, see below
git log --oneline main..upstream/main      # review
git merge upstream/main
```

- With `fetch.pruneTags` enabled, a plain `git fetch upstream` deletes the fork's local tags and brings in upstream's, even with `--no-tags`. Never push upstream's `v16.x`-style tags.
- To leave a change out, revert it after the merge, so that later merges do not bring it back.
- After a merge that touches stylesheets, convert new upstream colors to `light-dark()` pairs. Do not merge conflicts in `test/testdata/*.html` by hand; regenerate the snapshots.
- Resolve conflicts in `__version__`, the install instructions, and the fork notice in favor of the fork. The fork deleted `.github/workflows/release.yml`, `.github/workflows/docs.yml`, `.github/release`, and the `deploy` job in `main.yml`, which publish to PyPI and pdoc.dev; keep them deleted.
- The fork also deleted `.python-version`. The workflows name their Python version themselves; without that, `mhils/workflows` falls back to 3.13, where regenerating snapshots fails.
- `.github/workflows/pages.yml` is the fork's own. It publishes the API documentation of the `pdoc` module to https://medecau.github.io/pdoc/ on every push to `main`. It has a different name than upstream's `docs.yml` to avoid merge conflicts.

## Commands

Everything runs through `uv`; no separate install step.

```shell
uv run pdoc ./path/to/file.py            # live-reloading server on localhost:8080
uv run pdoc -o out/ some_module          # static HTML

uv run tox                               # lint + fast tests with coverage
uv run tox -e lint                       # ruff check + mypy (pdoc and test)
uv run tox -e old-dependencies           # meant for lowest dependency versions, see below
uv run ruff check --fix . && uv run ruff format .

uv run pytest -m "not slow"              # fast tests, seconds
uv run pytest                            # also renders most of the stdlib (test_smoke.py), under a minute
uv run pytest test/test_doc.py -k name   # single test
uv run pytest "test/test_snapshot.py::test_snapshots[html-misc]"   # single snapshot; formats are html and repr

uv run test/test_snapshot.py             # regenerate all snapshots
uv run test/test_snapshot.py misc enums  # regenerate only these snapshot ids

uv run docs/make.py                      # build upstream's website into docs/ (gitignored, not deployed from here)
```

- Arguments after `tox -e py --` replace the default `-m "not slow"`, so `uv run tox -e py -- -vvv` runs the slow tests too. CI does this.
- CI requires 100% coverage on Python 3.14 (Linux, macOS, Windows), measured with the slow tests. The fast subset alone can report 99%.
- Run lint and the full tests locally before pushing. Upstream's autofix job, which applies `ruff` fixes, formatting, and regenerated snapshots, should not be relied on.
- The tox environments do not install pytest, ruff, or mypy; those run from `.venv`. As a result, `old-dependencies` currently runs the tests against the locked versions, so a pass there does not prove compatibility with the lowest ones.
- `render_options` and `type_checking_imports` fail when run alone, because they rely on an earlier snapshot putting `test/testdata` on `sys.path`. Put another id first: `uv run test/test_snapshot.py misc render_options`.

## Architecture

`pdoc.pdoc()` in `pdoc/__init__.py` shows the whole pipeline:

1. `extract.walk_specs` turns CLI specs (module names, paths, `!regex` exclusions) into module names. Path specs modify `sys.path`.
2. `doc.Module.from_name` imports each module and wraps it in a tree of `Module` / `Class` / `Function` / `Variable` objects.
3. `render.html_module` and `html_index` pass those objects to Jinja2 templates in `pdoc/templates/`. `render.search_index` first converts them to JSON in `search.py`, precompiled with Node.js if available.

`web.py` calls `walk_specs` once at startup and otherwise loads modules lazily. Each module page request reloads that module and its already imported submodules. The search index is built once per server run and not refreshed.

### Things that span several files

- **Runtime objects and AST are merged.** Python keeps no docstrings for variables, so `doc_ast.py` parses the source for variable docstrings, annotations, and `self.x = ...` in `__init__`. `Namespace.members` in `doc.py` combines these with the live objects, Pydantic field metadata (`_pydantic.py`), and `.pyi` stubs (`doc_pyi.py`, which patches doc objects in place). `doc_types.empty` means "no value/annotation", as distinct from `None`.
- **Member visibility is mostly decided in the template.** `members` includes private names; the `is_public` macro in `templates/default/module.html.jinja2` filters them, and `linkify`, `link`, and `render.search_index` call that same macro. Macros return text, so results are tested with `| trim` or `.strip()`. Some filtering happens earlier, where `is_public` has no say: `doc.py` limits a module to its `__all__` (or, without one, drops imported names), and `Module.submodules` skips names starting with `_`.
- **`taken_from`** records where an object was originally defined. In classes it separates inherited members from own members; re-exported objects count as own. It also supplies link targets.
- **Docstrings** go through `docstrings.convert` (regex conversion of Google/NumPy/reST to Markdown), then `markdown2`, then `linkify`. Google and NumPy docstrings also pass through the reST step. A module's `__docformat__` overrides the configured format.
- **`pdoc.render` is global state.** `configure()` sets the option globals and template loader of the module-level `env`, and resets any option not passed to its default. A new rendering option touches `__main__.py`, `render.configure()`, the template, and usually the `render_options` snapshot.
- **Caching:** doc objects use `cached_property`, and many helpers use `@cache`.
  - A new cache whose key does not change when a module is reloaded needs clearing in `extract.invalidate_caches`.
  - `configure()` clears no caches. `docstrings.convert`, `to_html`, and `highlight` are cached on their arguments, so an option that changes their output must be passed as an argument, not read from `env.globals` inside them. Otherwise output depends on render order.
- **Importing user code:** `extract.mock_some_common_side_effects` replaces stdout, stderr, and stdin and blocks most subprocesses during import, so `print` debugging there shows nothing.
- **Templates are public API.** Users extend them, so blocks and `{% defaultmacro %}` names need to stay stable. Moved files remain in `templates/deprecated/`, which is searched last. `~/.config/pdoc` (or `$XDG_CONFIG_HOME/pdoc`) is searched before the built-in templates, so local overrides there change local output.
- **Light and dark mode** depends only on the CSS `color-scheme` property. `theme.css` sets `--pdoc-color-scheme`, `layout.css` applies it, and every color is a `light-dark()` pair. Do not use `prefers-color-scheme` queries in the stylesheets: they ignore custom single-color themes and the color scheme of pages that embed pdoc. Dark colors are derived, not picked: get them from `uv run test/test_theme.py "#rrggbb"`, which is also the test that checks them.

## Snapshot tests

Most behavior is covered by `test/test_snapshot.py`: each `Snapshot("id")` renders `test/testdata/id.py` and compares against `id.html` and `id.txt` (the `repr` of the doc tree).

To add a case, extend a fixture or create one, add it to the `snapshots` list, regenerate, and review the diff of the generated files. Unknown ids are silently ignored, so check that the files were written. Regeneration turns warnings into errors; declare expected ones with `Snapshot(warnings=[...])`.

Version-specific syntax goes in the matching `misc_py3XX.py`, registered with `min_version` and listed under `[tool.ruff.per-file-target-version]` in `pyproject.toml`. Regeneration skips snapshots that need a newer Python than the one in use and exits 1, so use 3.14 or later (`uv run --python 3.14 test/test_snapshot.py`). `misc_py314.py` is not registered yet: the `snapshots` list contains `misc_py313` twice instead.

## Keeping documentation current

When a change affects behavior, preferences, workflow, or project direction, update every file it makes outdated in the same change:

- `pdoc/__init__.py` docstring: this is the user documentation, published at https://medecau.github.io/pdoc/ (locally: `uv run pdoc pdoc`). Its list of Markdown extras should match `markdown_extensions` in `render_helpers.py`.
- `README.md`: the fork notice, the differences from upstream, and the install instructions.
- `CONTRIBUTING.md`, `pdoc/templates/README.md`, and `examples/`: whichever describe what changed.
- `CLAUDE.md`: commands, architecture, and any preference or change of direction the maintainer states, including in conversation.
