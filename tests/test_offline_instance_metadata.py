"""
tests/test_offline_instance_metadata.py — regression tests for the Metadata
field printed by `appinstances info`, `lsinstances info` and `tasks show`.

These call the plugin methods directly with a stub client, so neither the mock
server nor a live cluster is needed.
Run with:  pytest -m offline tests/test_offline_instance_metadata.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.offline

METADATA = {"team": "payments", "build": "1234"}

RESOURCES = [
    {"type": "CPU", "cores": {"0": [0]}},
    {"type": "MEMORY", "memoryInMB": {"0": 128}},
]


class StubClient:
    def __init__(self, response: dict):
        self.response = response

    def get(self, path: str, params=None, expected_status=200) -> dict:
        return self.response


@pytest.fixture
def plugin_classes():
    cli_dir = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(cli_dir))
    try:
        # plugins/__init__.py loads every plugin file and registers its classes.
        # Importing plugins.<name> again would register them a second time and
        # break later DroveCli parser setup, so use the registered classes.
        from plugins import DrovePlugin
        yield {cls.__module__: cls for cls in DrovePlugin.plugins}
    finally:
        sys.path.pop(0)


def _run(plugin, method: str, raw: dict, options: SimpleNamespace):
    plugin.drove_client = StubClient(raw)
    getattr(plugin, method)(options)


def _assert_metadata_printed(out: str):
    metadata_lines = [line for line in out.splitlines() if line.startswith("Metadata")]
    assert len(metadata_lines) == 1, out
    assert "team: payments" in metadata_lines[0]
    assert "build: 1234" in metadata_lines[0]


def test_appinstances_info_prints_metadata(plugin_classes, capsys):
    raw = {
        "instanceId": "AI-1", "appId": "TEST_APP-1", "state": "HEALTHY",
        "localInfo": {}, "resources": RESOURCES, "metadata": METADATA,
        "errorMessage": "", "created": 1700000000000, "updated": 1700000001000,
    }
    _run(plugin_classes["appinstances.py"](), "show_instance", raw,
         SimpleNamespace(app_id="TEST_APP-1", instance_id="AI-1"))
    _assert_metadata_printed(capsys.readouterr().out)


def test_lsinstances_info_prints_metadata(plugin_classes, capsys):
    raw = {
        "instanceId": "SI-1", "serviceId": "TEST_LOCAL_SERVICE-1", "state": "HEALTHY",
        "localInfo": {}, "resources": RESOURCES, "metadata": METADATA,
        "errorMessage": "", "created": 1700000000000, "updated": 1700000001000,
    }
    _run(plugin_classes["localserviceinstances.py"](), "show_instance", raw,
         SimpleNamespace(service_id="TEST_LOCAL_SERVICE-1", instance_id="SI-1"))
    _assert_metadata_printed(capsys.readouterr().out)


def test_tasks_show_prints_metadata(plugin_classes, capsys):
    raw = {
        "sourceAppName": "TEST_APP", "taskId": "T0012", "instanceId": "TI-1",
        "state": "RUNNING", "hostname": "exec-host-1", "resources": RESOURCES,
        "executable": {"type": "DOCKER", "url": "docker://mock-task"},
        "volumes": [], "logging": {"type": "LOCAL"}, "metadata": METADATA,
        "taskResult": {}, "errorMessage": "",
        "created": 1700000000000, "updated": 1700000001000,
    }
    _run(plugin_classes["tasks.py"](), "show_task", raw,
         SimpleNamespace(source_app="TEST_APP", task_id="T0012"))
    _assert_metadata_printed(capsys.readouterr().out)
