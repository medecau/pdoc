# Contributing

As an open source project, pdoc welcomes contributions of all forms. If you would like to bring the project forward,
please consider contributing in the following areas:

- **Maintenance:** We are *incredibly* thankful for individuals who are stepping up and helping with maintenance. This
  includes (but is not limited to) helping out other users, creating minimal examples for existing bug reports, updating
  documentation, fixing minor bugs that have recently been reported, reviewing pull requests, or picking up stale ones.
- **Code Contributions:** We actively mark issues that we consider are
  [good first contributions](https://github.com/mitmproxy/pdoc/labels/help-wanted). If you intend to work on a larger
  contribution to the project, please come talk to us first. We are very careful not to introduce any feature creep.

## Development Setup

To get started hacking on pdoc, please install [uv](https://docs.astral.sh/uv/). Then, do the following:

```shell
git clone https://github.com/medecau/pdoc.git
cd pdoc
uv run pdoc --help
```

## Testing

If you've followed the procedure above, you already have all the development requirements installed, and you can run the
basic test suite with [tox](https://tox.readthedocs.io/):

```shell
uv run tox
```

Please ensure that all patches are accompanied by matching changes in the test suite. The project strictly maintains
100% test coverage.

### Fixing Snapshot Tests

pdoc makes heavy use of snapshot tests, which compare the rendered output with a stored copy in the [test/testdata](test/testdata) directory.
These tests are very useful to catch regressions, but also have a tendency to break quickly. You can overwrite failing snapshots tests by running

```shell
uv run test/test_snapshot.py
```

Alternatively, CI will automatically update all snapshots.

## Documentation

Please check [docs/README.md](./docs/README.md) for instructions.


## Versions

This fork is installed from git and is not published to PyPI. Versions are date-based, `YYYY.M.N`: year, month without a
leading zero, and a number that starts at 0 each month. To make a new version:

1. Set `__version__` in `pdoc/__init__.py` and push to `main`.
2. Tag that commit `v<version>`, for example `v2026.12.0`, and push the tag.
