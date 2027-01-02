"""Hooks for the whole suite: no test leaves the clock pinned (see `guardia_orologio`)."""

from .guardia_orologio import (  # noqa: F401
    pytest_make_collect_report,
    pytest_runtest_makereport,
    pytest_runtest_setup,
    pytest_runtest_teardown,
)
