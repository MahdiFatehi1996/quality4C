# One release for the three tools

quality4C ships crap4C, dry4C, and mutate4C as three entry points of one Python distribution and releases them as one suite: a single `quality4c-vX.Y.Z` tag, one changelog, and one version in the root `pyproject.toml`. Release Please opens the release pull request from Conventional Commits; publishing creates a GitHub Release with source archives plus built wheels and sdists, and does not publish to PyPI. The tools share the metrics-snapshot contract and change together, so three independent version streams would add coordination cost without a consumer benefit.

**Considered Options**: three Release Please packages with `crap4c-v…`, `dry4c-v…`, and `mutate4c-v…` tags (independent cadence, three changelogs, more moving parts); PyPI Trusted Publishing (public install path, but an account and release surface the current users do not need).

**Consequences**: a change to one package bumps all three. PyPI publishing can be added later without changing the tag scheme.
