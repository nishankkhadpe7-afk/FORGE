
"""Pytest plugin copied into a disposable checkout only when tracing mutation locations."""

import json
import os
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import pytest


@lru_cache(maxsize=4096)
def normalized_path(path):
    return os.path.normcase(os.path.abspath(os.path.realpath(path)))


root = Path.cwd()
wanted = json.loads((root / ".forge-coverage-input.json").read_bytes())
locations = defaultdict(dict)

for location in wanted:
    path, number = location.rsplit(":", 1)
    resolved = normalized_path(root / path)
    locations[resolved][int(number)] = location

covered = defaultdict(set)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item, nextitem):
    match = re.match(r"test_r([0-9]+)_", item.name)
    if not match:
        return (yield)

    requirement = f"R{match[1]}"

    def trace(frame, event, arg):
        filename = normalized_path(frame.f_code.co_filename)
        lines = locations.get(filename)

        if lines and event == "line" and frame.f_lineno in lines:
            covered[lines[frame.f_lineno]].add(requirement)

        return trace

    previous = sys.gettrace()
    sys.settrace(trace)

    try:
        return (yield)
    finally:
        sys.settrace(previous)


def pytest_sessionfinish(session, exitstatus):
    result = {
        location: sorted(requirements)
        for location, requirements in covered.items()
    }

    (root / ".forge-coverage-result.json").write_text(
        json.dumps(result), encoding="utf-8"
    )
