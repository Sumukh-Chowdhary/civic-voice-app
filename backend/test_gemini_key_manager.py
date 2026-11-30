"""Tests for GeminiKeyManager: rotation, failover, cooldown, safety."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from services.gemini_key_manager import (
    GeminiKeyManager,
    GeminiRequestError,
    GeminiUnavailableError,
    INVALID_KEY,
    INVALID_REQUEST,
    QUOTA_EXHAUSTED,
    RATE_LIMIT,
    SERVER_ERROR,
    UNSUPPORTED_MODEL,
    classify_error,
)

# ---------------- fakes ----------------

class FakeResp:
    def __init__(self, text="ok"):
        self.text = text

class FakeModels:
    def __init__(self, client):
        self._client = client
    def generate_content(self, model, contents, config):
        behavior = self._client.behavior
        if callable(behavior):
            return behavior(self._client.key, model, contents, config)
        if isinstance(behavior, Exception):
            raise behavior
        return FakeResp(behavior)

class FakeClient:
    def __init__(self, key, behavior):
        self.key = key
        self.behavior = behavior
        self.models = FakeModels(self)

def factory(behavior_map):
    """client_factory(key) -> FakeClient; behavior_map: key -> behavior/exception."""
    def make(key):
        return FakeClient(key, behavior_map.get(key, "ok"))
    return make

def nosleep(_seconds):
    return None

def raise_exc(code, msg="err"):
    e = RuntimeError(f"{code} {msg}")
    e.code = code
    return e

# ---------------- construction ----------------

def test_no_keys_configured():
    m = GeminiKeyManager(keys=[], sleep_fn=nosleep)
    assert m.configured_keys == 0
    with pytest.raises(GeminiUnavailableError):
        m.generate_content("hi")
    st = m.status()
    assert st["configured_keys"] == 0 and st["available_keys"] == 0

def test_single_key():
    m = GeminiKeyManager(keys=["k1"], sleep_fn=nosleep,
                         client_factory=factory({"k1": "hello"}))
    assert m.generate_content("x") == "hello"
    assert m.status()["total_successes" if False else "available_keys"] == 1

def test_five_keys_max_and_dedup():
    keys = [f"k{i}" for i in range(8)]
    m = GeminiKeyManager(keys=keys, max_keys=5, sleep_fn=nosleep, client_factory=factory({}))
    assert m.configured_keys == 5
    # duplicates removed
    m2 = GeminiKeyManager(keys=["a", "a", "b"], sleep_fn=nosleep, client_factory=factory({}))
    assert m2.configured_keys == 2

def test_from_env_numbered_and_legacy(monkeypatch):
    for k in list(__import__("os").environ):
        if k.startswith("GEMINI_API_KEY"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY_1", "n1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "n2")
    monkeypatch.setenv("GEMINI_API_KEY_5", "n5")
    monkeypatch.setenv("GEMINI_API_KEY", "legacy")
    monkeypatch.setenv("GEMINI_MAX_KEYS", "5")
    monkeypatch.setenv("GEMINI_KEY_ROTATION", "true")
    monkeypatch.setenv("GEMINI_RETRY_MAX", "5")
    monkeypatch.setenv("GEMINI_COOLDOWN_SECONDS", "60")
    monkeypatch.setenv("GEMINI_REQUEST_TIMEOUT", "30")
    m = GeminiKeyManager.from_env(sleep_fn=nosleep, client_factory=factory({}))
    assert m.configured_keys == 4  # n1,n2,n5 + legacy
    assert m.rotation is True and m.retry_max == 5
    assert m.cooldown_seconds == 60 and m.request_timeout == 30

def test_missing_keys_from_env(monkeypatch):
    for k in list(__import__("os").environ):
        if k.startswith("GEMINI_API_KEY"):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    m = GeminiKeyManager.from_env(sleep_fn=nosleep, client_factory=factory({}))
    assert m.configured_keys == 0

# ---------------- round robin ----------------

def test_round_robin_distribution():
    used = []
    def make(key):
        return FakeClient(key, lambda k, *a, **kw: (used.append(k), FakeResp("ok"))[1])
    m = GeminiKeyManager(keys=["k1", "k2", "k3"], sleep_fn=nosleep, client_factory=make)
    for _ in range(6):
        m.generate_content("x")
    assert used == ["k1", "k2", "k3", "k1", "k2", "k3"]
    assert m.status()["current_rotation_position"] == 0

def test_rotation_disabled():
    used = []
    def make(key):
        return FakeClient(key, lambda k, *a, **kw: (used.append(k), FakeResp("ok"))[1])
    m = GeminiKeyManager(keys=["k1", "k2"], rotation=False, sleep_fn=nosleep, client_factory=make)
    m.generate_content("x"); m.generate_content("x")
    assert used == ["k1", "k1"]

# ---------------- failover ----------------

def test_429_failover_to_other_key():
    m = GeminiKeyManager(keys=["bad", "good"], retry_max=5, sleep_fn=nosleep,
                         client_factory=factory({"bad": raise_exc(429, "rate limit"), "good": "ok"}))
    assert m.generate_content("x") == "ok"
    st = m.status()
    k0 = next(k for k in st["keys"] if k["key_index"] == 0)
    assert k0["last_error_category"] in (RATE_LIMIT, QUOTA_EXHAUSTED)
    assert k0["status"] == "cooldown"

def test_429_quota_exhausted_failover():
    m = GeminiKeyManager(keys=["a", "b"], sleep_fn=nosleep,
                         client_factory=factory({"a": raise_exc(429, "quota exceeded"), "b": "ok"}))
    assert m.generate_content("x") == "ok"

def test_503_retry_then_success():
    calls = {"n": 0}
    def flaky(key, *a, **kw):
        calls["n"] += 1
        if calls["n"] < 3:
            raise raise_exc(503, "unavailable")
        return FakeResp("recovered")
    m = GeminiKeyManager(keys=["a"], retry_max=5, sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, flaky))
    assert m.generate_content("x") == "recovered"
    assert calls["n"] >= 3

def test_503_category():
    assert classify_error(raise_exc(503, "unavailable")) == SERVER_ERROR

def test_invalid_key_disabled_not_retried():
    calls = {"n": 0}
    def bad(key, *a, **kw):
        calls["n"] += 1
        raise raise_exc(401, "invalid api key")
    m = GeminiKeyManager(keys=["a", "b"], retry_max=5, sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, bad if key == "a" else "ok"))
    # 'a' invalid -> falls to 'b'
    assert m.generate_content("x") == "ok"
    st = m.status()
    k0 = next(k for k in st["keys"] if k["key_index"] == 0)
    assert k0["invalid"] is True and k0["status"] == "invalid"
    assert classify_error(raise_exc(401, "x")) == INVALID_KEY

def test_invalid_request_not_retried():
    calls = {"n": 0}
    def badreq(key, *a, **kw):
        calls["n"] += 1
        raise raise_exc(400, "invalid argument")
    m = GeminiKeyManager(keys=["a", "b"], retry_max=5, sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, badreq))
    with pytest.raises(GeminiRequestError):
        m.generate_content("x")
    assert calls["n"] == 1  # not retried across keys
    assert classify_error(raise_exc(400, "x")) == INVALID_REQUEST

def test_unsupported_model_not_retried():
    calls = {"n": 0}
    def badmodel(key, *a, **kw):
        calls["n"] += 1
        raise raise_exc(404, "model not found")
    m = GeminiKeyManager(keys=["a", "b"], retry_max=5, sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, badmodel))
    with pytest.raises(GeminiRequestError):
        m.generate_content("x", model="nope")
    assert calls["n"] == 1
    assert classify_error(raise_exc(404, "model not found")) == UNSUPPORTED_MODEL

# ---------------- exhaustion ----------------

def test_all_keys_exhausted_raises():
    m = GeminiKeyManager(keys=["a", "b"], retry_max=3, sleep_fn=nosleep,
                         client_factory=factory({"a": raise_exc(429, "rate limit"),
                                                 "b": raise_exc(429, "rate limit")}))
    with pytest.raises(GeminiUnavailableError):
        m.generate_content("x")
    st = m.status()
    assert st["available_keys"] == 0

def test_all_invalid_keys_exhausted():
    m = GeminiKeyManager(keys=["a", "b"], sleep_fn=nosleep,
                         client_factory=factory({"a": raise_exc(403, "forbidden"),
                                                 "b": raise_exc(401, "unauthenticated")}))
    with pytest.raises(GeminiUnavailableError):
        m.generate_content("x")
    assert m.status()["invalid_keys"] == 2

# ---------------- cooldown + recovery ----------------

def test_cooldown_and_recovery():
    now = {"t": 1000.0}
    def clock():
        return now["t"]
    state = {"fail": True}
    def flaky(key, *a, **kw):
        if state["fail"]:
            raise raise_exc(429, "rate limit")
        return FakeResp("ok")
    m = GeminiKeyManager(keys=["a"], retry_max=1, cooldown_seconds=60.0, sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, flaky), clock=clock)
    with pytest.raises(GeminiUnavailableError):
        m.generate_content("x")
    st = m.status()
    assert st["available_keys"] == 0 and st["temporarily_unavailable_keys"] == 1
    assert st["keys"][0]["cooldown_remaining_seconds"] == 60.0
    # still cooling down
    with pytest.raises(GeminiUnavailableError):
        m.generate_content("x")
    # advance past cooldown; key recovers
    now["t"] += 61.0
    state["fail"] = False
    assert m.generate_content("x") == "ok"
    assert m.status()["available_keys"] == 1

# ---------------- concurrency ----------------

def test_concurrent_requests_safe():
    counter = {"ok": 0}
    lock = threading.Lock()
    def work(key, *a, **kw):
        with lock:
            counter["ok"] += 1
        return FakeResp("ok")
    m = GeminiKeyManager(keys=["k1", "k2", "k3"], sleep_fn=nosleep,
                         client_factory=lambda key: FakeClient(key, work))
    def task(_):
        return m.generate_content("x")
    with ThreadPoolExecutor(max_workers=16) as ex:
        results = list(ex.map(task, range(64)))
    assert all(r == "ok" for r in results)
    assert counter["ok"] == 64
    st = m.status()
    total_success = sum(k["total_successes"] for k in st["keys"])
    assert total_success == 64

# ---------------- secret safety ----------------

def test_no_secret_in_status_or_repr():
    secret = "SUPER-SECRET-KEY-12345"
    m = GeminiKeyManager(keys=[secret, "other-secret"], sleep_fn=nosleep,
                         client_factory=factory({}))
    m.generate_content("x")
    blob = json.dumps(m.status()) + repr(m) + repr(m._states[0])
    assert secret not in blob and "other-secret" not in blob
    assert m.status()["keys"][0]["key_index"] == 0

def test_logging_never_contains_key(caplog):
    secret = "LEAK-ME-KEY"
    m = GeminiKeyManager(keys=[secret, "k2"], sleep_fn=nosleep,
                         client_factory=factory({secret: raise_exc(429, "rate limit"), "k2": "ok"}))
    m.generate_content("x")
    assert secret not in caplog.text

def test_validate_config_without_printing(capsys):
    m = GeminiKeyManager(keys=["sekret"], sleep_fn=nosleep, client_factory=factory({}))
    _ = m.status()
    captured = capsys.readouterr()
    assert "sekret" not in captured.out and "sekret" not in captured.err
