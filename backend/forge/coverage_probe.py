"""Pytest plugin copied into a disposable checkout only when tracing mutation locations."""

import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest


root = Path.cwd()
wanted = json.loads((root / ".forge-coverage-input.json").read_bytes())
locations = defaultdict(dict)
for location in wanted:
    path, number = location.rsplit(":", 1)
    locations[os.path.normcase(str((root / path).resolve()))][int(number)] = location
covered = defaultdict(set)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item, nextitem):
    match = re.match(r"test_r([0-9]+)_", item.name)
    if not match:
        return (yield)
    requirement = f"R{match[1]}"

    def trace(frame, event, arg):
        lines = locations.get(os.path.normcase(frame.f_code.co_filename))
        if not lines:
            return None
        if event == "line" and frame.f_lineno in lines:
            covered[lines[frame.f_lineno]].add(requirement)
        return trace

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        return (yield)
    finally:
        sys.settrace(previous)


def pytest_sessionfinish(session, exitstatus):
    (root / ".forge-coverage-result.json").write_text(
        json.dumps({location: sorted(requirements) for location, requirements in covered.items()}), encoding="utf-8"
    )
