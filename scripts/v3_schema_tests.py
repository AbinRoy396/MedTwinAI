"""Opt-in pytest plugin for the isolated loopback schema suite only."""

import pytest


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    selected, other = [], []
    for item in items:
        group = selected if "postgres_schema" in item.fixturenames else other
        group.append(item)
    if len(selected) < 88:
        raise pytest.UsageError("Missing PostgreSQL coverage relative to V3 baseline")
    config.hook.pytest_deselected(items=other)
    items[:] = selected
