"""
tests/test_offline_errors.py — offline tests for how Drove API errors are printed.

All tests use the mock Drove server or a hand-built DroveException; no live
cluster is required.
Run with:  pytest -m offline tests/test_offline_errors.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import droveclient
import droveutils

pytestmark = pytest.mark.offline


def printed_error(capsys, api_response) -> str:
    """Return what print_drove_error prints for a 400 with the given body."""
    error = droveclient.DroveException(400, "call failed", api_response=api_response)
    droveutils.print_drove_error(error, False)
    return capsys.readouterr().out


class TestOfflineErrorOutput:
    def test_failure_without_data_prints_server_message(self, offline_env):
        from conftest import drove_ok
        out = drove_ok("apps", "summary", "NO_SUCH_APP-1")
        assert out == "Error: [404 - ERROR] App NO_SUCH_APP-1 not found.\n"

    def test_null_data_prints_server_message(self, capsys):
        out = printed_error(capsys, {"status": "FAILED", "data": None,
                                     "message": "App not found"})
        assert out == "Error: [400 - FAILED] App not found.\n"

    def test_validation_errors_are_listed(self, capsys):
        out = printed_error(capsys, {"status": "FAILED",
                                     "data": {"validationErrors": ["name is required"]},
                                     "message": "Command validation failure"})
        assert out == ("Error: [400 - FAILED] Command validation failure.\n"
                       "Validation errors:\n"
                       "  - name is required\n")

    @pytest.mark.parametrize("body", [
        {"code": 400, "message": "HTTP 400 Bad Request"},
        ["bad request"],
        "bad request",
    ])
    def test_body_not_from_drove_uses_generic_error(self, capsys, body):
        out = printed_error(capsys, body)
        assert out == "Error making Drove call: call failed\n"
