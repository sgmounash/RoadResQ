from __future__ import annotations

import sys
from types import ModuleType

import pytest
import requests


class _Block:
    def __init__(self, app):
        self.app = app

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def __getattr__(self, name):
        return lambda *args, **kwargs: self.app.call(name, *args, **kwargs)


class _StreamlitStub(ModuleType):
    """Enough of the Streamlit surface for deterministic page render checks."""

    def __init__(self):
        super().__init__("streamlit")
        self.secrets = {}
        self.session_state = {}
        self.sidebar = _Block(self)

    def call(self, name, *args, **kwargs):
        if name in {"container", "expander", "form", "spinner"}:
            return _Block(self)
        if name in {"columns", "tabs"}:
            spec = args[0]
            count = len(spec) if isinstance(spec, (list, tuple)) else int(spec)
            return [_Block(self) for _ in range(count)]
        if name in {"selectbox", "radio"}:
            options = args[1] if len(args) > 1 else kwargs.get("options", [])
            index = kwargs.get("index", 0)
            return options[index] if options else None
        if name == "checkbox":
            return kwargs.get("value", False)
        if name == "number_input":
            return kwargs.get("value", kwargs.get("min_value", 0))
        if name in {"text_input", "text_area"}:
            return kwargs.get("value", "")
        if name in {"date_input", "time_input"}:
            return kwargs.get("value")
        if name in {"button", "form_submit_button"}:
            return False
        return None

    def __getattr__(self, name):
        return lambda *args, **kwargs: self.call(name, *args, **kwargs)


_st = _StreamlitStub()
sys.modules["streamlit"] = _st

from roadresq.api_client import RoadResQClient  # noqa: E402
from roadresq.demo_client import DemoModeClient  # noqa: E402
from roadresq.pages import (  # noqa: E402
    ambulances,
    communications,
    dashboard,
    handovers,
    hospitals,
    incident_management,
    readiness,
    report_incident,
    system_health,
)

PAGES = [
    dashboard.render,
    report_incident.render,
    incident_management.render,
    hospitals.render,
    ambulances.render,
    communications.render,
    readiness.render,
    handovers.render,
    system_health.render,
]


class _UnavailableSession:
    def request(self, *args, **kwargs):
        raise requests.ConnectionError("backend unavailable")


@pytest.mark.parametrize("render", PAGES, ids=["dashboard", "report", "incidents", "hospitals", "ambulances", "communications", "readiness", "handovers", "system-health"])
def test_each_page_renders_in_demo_mode(render):
    _st.session_state.clear()
    render(DemoModeClient(_st.session_state))


@pytest.mark.parametrize("render", PAGES, ids=["dashboard", "report", "incidents", "hospitals", "ambulances", "communications", "readiness", "handovers", "system-health"])
def test_each_page_renders_when_live_backend_is_unavailable(render):
    _st.session_state.clear()
    client = RoadResQClient("http://127.0.0.1:8001", "local-test-key", session=_UnavailableSession())
    render(client)
