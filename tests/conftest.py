"""Keep a mutant from launching coverage against the project under test.

`run()` falls through into `run_coverage` when a mutant skips the help return.
That would delete `target/coverage/c/lcov.info` and run gcovr against this
project.
"""

import pytest


@pytest.fixture(autouse=True)
def do_not_launch_project_coverage(monkeypatch):
    monkeypatch.setattr("crap4c.cli.run_coverage", lambda *_args, **_kwargs: None)
