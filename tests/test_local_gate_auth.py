"""Offline unit tests for optional `KROUTER_GATE_2B_AUTH_TOKEN` Bearer auth.

Covers (mocking HTTP opener, no network or model needed):
- Default unset/empty token sends zero `Authorization` header (identical to before).
- Token set attaches `Bearer ...` on `/health` and all gate call endpoints for https and loopback.
- Plain non-loopback `http://` never attaches credentials (cleartext protection).
- HTTP 401 / error paths and `krouter doctor` output never echo or leak the token.
- `KROUTER_GATE_2B_AUTH_TOKEN` never bypasses `KROUTER_GATE_2B_ALLOW_REMOTE` gating.
"""

from __future__ import annotations

import io
import os
import subprocess
import sys
import traceback
import urllib.error
import urllib.request
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skill/krouter/scripts"
sys.path.insert(0, str(SCRIPTS))

import local_gate  # noqa: E402

TOKEN = "unit-test-secret-bearer-token-9f8e7d6c"
CHAT_BODY = (
    b'{"choices":[{"message":{"content":"1"},'
    b'"logprobs":{"content":[{"top_logprobs":[{"token":"1","logprob":0.0}]}]}}]}'
)
HEALTH_BODY = b'{"status":"ok"}'


class _FakeResponse:
    def __init__(self, body: bytes, status: int = 200):
        self._body = body
        self.status = status

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeOpener:
    def __init__(self, calls: list, error: Exception | None = None):
        self.calls = calls
        self.error = error

    def open(self, req, timeout=None):
        self.calls.append((req.get_full_url(), req.get_header("Authorization"), req.headers))
        if self.error is not None:
            raise self.error
        body = HEALTH_BODY if req.get_full_url().endswith("/health") else CHAT_BODY
        return _FakeResponse(body)


@pytest.fixture()
def http_spy(monkeypatch):
    for k in (local_gate.GATE_2B_AUTH_TOKEN_ENV, local_gate.GATE_2B_URL_ENV, "KROUTER_GATE_2B_ALLOW_REMOTE"):
        monkeypatch.delenv(k, raising=False)
    local_gate._PROBE_CACHE.clear()
    calls: list = []
    state = {"error": None}
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a, **kw: _FakeOpener(calls, state["error"]))
    yield calls, state
    local_gate._PROBE_CACHE.clear()


def _call_all_endpoints(base_url: str):
    local_gate._PROBE_CACHE.clear()
    local_gate._probe_health(base_url, timeout=1.0)
    local_gate.call_gate_2b(base_url, "prompt")
    local_gate.call_gate_2b_probs(base_url, "prompt", 4)
    local_gate.call_gate_2b_verify(base_url, "prompt")


def test_unset_token_sends_no_authorization_header(http_spy, monkeypatch):
    calls, _ = http_spy
    monkeypatch.delenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, raising=False)
    _call_all_endpoints("https://gate.example.com")
    _call_all_endpoints("http://127.0.0.1:18080")
    assert len(calls) == 8
    for url, auth, hdrs in calls:
        assert auth is None
        if url.endswith("/v1/chat/completions"):
            assert hdrs == {"Content-type": "application/json"}
        else:
            assert hdrs == {}


@pytest.mark.parametrize("raw", ["", "   "])
def test_empty_or_blank_token_sends_no_authorization_header(http_spy, monkeypatch, raw):
    calls, _ = http_spy
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, raw)
    _call_all_endpoints("https://gate.example.com")
    assert len(calls) == 4
    for _, auth, _ in calls:
        assert auth is None


@pytest.mark.parametrize("base_url", ["https://gate.example.com", "https://gate.example.com:8443/", "http://127.0.0.1:18080", "http://localhost:18080"])
def test_token_attaches_bearer_on_health_and_gate_calls(http_spy, monkeypatch, base_url):
    calls, _ = http_spy
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, TOKEN)
    _call_all_endpoints(base_url)
    assert len(calls) == 4
    assert [u for u, _, _ in calls][0].endswith("/health")
    assert sum(1 for u, _, _ in calls if u.endswith("/v1/chat/completions")) == 3
    for url, auth, _ in calls:
        assert auth == f"Bearer {TOKEN}", f"missing auth on {url}"


def test_gate_2b_health_public_entry_carries_token(http_spy, monkeypatch):
    calls, _ = http_spy
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, TOKEN)
    ok, _ = local_gate.gate_2b_health("https://gate.example.com", bypass_cache=True)
    assert ok is True
    assert len(calls) == 1
    assert calls[0][1] == f"Bearer {TOKEN}"


def test_plain_non_loopback_http_never_sends_token(http_spy, monkeypatch):
    calls, _ = http_spy
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, TOKEN)
    monkeypatch.setenv("KROUTER_GATE_2B_ALLOW_REMOTE", "1")
    _call_all_endpoints("http://192.0.2.10:18080")
    assert len(calls) == 4
    for url, auth, _ in calls:
        assert auth is None, f"cleartext leak to {url}"
        assert url.startswith("http://192.0.2.10:18080/")


def test_control_chars_in_token_are_not_sent_and_not_echoed(http_spy, monkeypatch):
    calls, _ = http_spy
    bad = "secret\nX-Injected: 1"
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, bad)
    _call_all_endpoints("https://gate.example.com")
    assert len(calls) == 4
    for _, auth, _ in calls:
        assert auth is None


def test_http_401_and_error_traceback_do_not_leak_token(http_spy, monkeypatch):
    _, state = http_spy
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, TOKEN)
    err = urllib.error.HTTPError("https://gate.example.com/v1/chat/completions", 401, "Unauthorized", {}, io.BytesIO(b'{"error":"bad key"}'))
    state["error"] = err

    ok, _ = local_gate._probe_health("https://gate.example.com", timeout=1.0)
    assert ok is False

    with pytest.raises(urllib.error.HTTPError) as exc_info:
        local_gate.call_gate_2b("https://gate.example.com", "prompt")
    formatted = "".join(traceback.format_exception(type(exc_info.value), exc_info.value, exc_info.value.__traceback__))
    assert TOKEN not in str(exc_info.value)
    assert TOKEN not in repr(exc_info.value)
    assert TOKEN not in formatted


def test_doctor_output_does_not_leak_token(tmp_path):
    env = dict(os.environ)
    env[local_gate.GATE_2B_AUTH_TOKEN_ENV] = TOKEN
    env["KROUTER_GATE_2B_URL"] = "http://127.0.0.1:9"  # closed loopback port, no external traffic
    env["KROUTER_VAULT"] = str(tmp_path)
    env["PYTHONPATH"] = os.pathsep.join([str(REPO / "sdk/krouter"), str(SCRIPTS)] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    code = "import doctor; raise SystemExit(doctor.run(None))"
    proc = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=90)
    combined = (proc.stdout or "") + (proc.stderr or "")
    assert TOKEN not in combined


def test_auth_token_does_not_bypass_allow_remote_gate(monkeypatch):
    monkeypatch.setenv(local_gate.GATE_2B_AUTH_TOKEN_ENV, TOKEN)
    monkeypatch.setenv("KROUTER_GATE_2B_URL", "https://gate.example.com")
    monkeypatch.delenv("KROUTER_GATE_2B_ALLOW_REMOTE", raising=False)
    assert local_gate.gate_2b_url() == ""
    monkeypatch.setenv("KROUTER_GATE_2B_ALLOW_REMOTE", "1")
    assert local_gate.gate_2b_url() == "https://gate.example.com"
