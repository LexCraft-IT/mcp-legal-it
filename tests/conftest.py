"""Hooks for the whole suite: no test leaves the clock pinned (see `guardia_orologio`)."""

from .guardia_orologio import pytest_make_collect_report, pytest_runtest_setup, pytest_runtest_teardown  # noqa: F401
