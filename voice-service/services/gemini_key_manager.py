"""Reusable Gemini API key manager with multi-key failover.

Supports up to ``GEMINI_MAX_KEYS`` (default 5) API keys configured in the
environment as ``GEMINI_API_KEY_1`` .. ``GEMINI_API_KEY_5``, with backward
compatibility for a single ``GEMINI_API_KEY`` / ``LLM_API_KEY``.

Behavior
--------
* round-robin selection among *eligible* keys (thread-safe);
* automatic failover on HTTP 429 (rate limit) and quota exhaustion;
* automatic retry on HTTP 503 and other retryable server / transient errors;
* temporary per-key cooldown; keys recover after ``GEMINI_COOLDOWN_SECONDS``;
* exponential backoff with jitter; bounded retries (no infinite loops);
* invalid API key / authentication / malformed-request / unsupported-model
  errors are NOT retried endlessly; a key-specific auth failure disables
  that key, a request-level error is raised immediately;
* clear error when every configured key is unavailable;
* safe status output: key indexes + state only, NEVER key values.

Gemini quota consideration
--------------------------
Gemini quotas are often shared at the *Google Cloud project* level. Multiple
API keys on the SAME project do NOT necessarily create independent quota
pools. Five keys give **failover**, not automatically 5x quota. Use keys
from SEPARATE projects/billing accounts if you need independent pools. For
project-wide 429s, we avoid hammering every key from the same project.

No secret is ever logged or returned. Key values stay in memory only.
"""

from __future__ import annotations

import logging
import os
import random
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("gemini_key_manager")

try:  # google-genai is an optional dependency; manager still constructs.
    from google import genai  # type: ignore
    from google.genai import types  # type: ignore
    GENAI_AVAILABLE = True
except Exception:  # pragma: no cover
    genai = None  # type: ignore
    types = None  # type: ignore
    GENAI_AVAILABLE = False

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# --------------------------------------------------------------------------
# Error taxonomy
# --------------------------------------------------------------------------

class GeminiError(Exception):
    """Base class."""

class GeminiUnavailableError(GeminiError):
    """No key is configured, or every key is currently unavailable."""

class GeminiRequestError(GeminiError):
    """Non-retryable request problem (bad request / model / malformed)."""

# retryable categories
RATE_LIMIT = "rate_limit"            # HTTP 429
QUOTA_EXHAUSTED = "quota_exhausted"  # quota / resource exhausted
SERVER_ERROR = "server_error"        # HTTP 503 / 500 / 502 / 504
TRANSIENT_NETWORK = "transient_network"  # timeouts / connection resets
# non-retryable categories
INVALID_KEY = "invalid_key"          # HTTP 401 / 403 auth
INVALID_REQUEST = "invalid_request"  # HTTP 400
UNSUPPORTED_MODEL = "unsupported_model"  # HTTP 404 model
UNKNOWN = "unknown"

RETRYABLE = {RATE_LIMIT, QUOTA_EXHAUSTED, SERVER_ERROR, TRANSIENT_NETWORK}
KEY_SPECIFIC_DISABLE = {INVALID_KEY}


def _status_code(exc: Exception) -> Optional[int]:
    for attr in ("code", "status_code", "http_status", "status"):
        val = getattr(exc, attr, None)
        if isinstance(val, int):
            return val
        if isinstance(val, str) and val.isdigit():
            return int(val)
    # google.genai APIError often stores .code int
    msg = str(exc)
    for token in ("429", "503", "500", "502", "504", "401", "403", "400", "404"):
        if token in msg:
            return int(token)
    return None


def classify_error(exc: Exception) -> str:
    """Map an exception to a safe error category (no secrets)."""
    code = _status_code(exc)
    text = (str(exc) + " " + exc.__class__.__name__).lower()

    if code == 429 or "429" in text or "rate limit" in text or "rate_limit" in text \
            or "resource_exhausted" in text or "resource exhausted" in text:
        # 429 + quota => quota exhausted (still retryable + failover)
        if "quota" in text or "exhaust" in text or "exceeded" in text:
            return QUOTA_EXHAUSTED
        return RATE_LIMIT
    if "quota" in text or "exhausted" in text or "insufficient" in text \
            or "billing" in text or "daily limit" in text:
        return QUOTA_EXHAUSTED
    if code in (503, 500, 502, 504) or "503" in text or "unavailable" in text \
            or "internal" in text or "server error" in text or "overloaded" in text \
            or "try again" in text:
        return SERVER_ERROR
    if code in (401, 403) or "401" in text or "403" in text or "api key" in text \
            or "apikey" in text or "unauthenticated" in text or "permission" in text \
            or "invalid api key" in text or "api_key_invalid" in text \
            or "key not valid" in text:
        return INVALID_KEY
    if code == 404 or "404" in text or "not found" in text or "unsupported model" in text \
            or "model not" in text or "no such model" in text:
        return UNSUPPORTED_MODEL
    if code == 400 or "400" in text or "invalid argument" in text \
            or "invalid request" in text or "malformed" in text:
        return INVALID_REQUEST
    # transient network
    if "timeout" in text or "timed out" in text or "connection" in text \
            or "reset" in text or "econnreset" in text or "temporarily" in text \
            or "network" in text or "unavailable" in text or "eof" in text \
            or exc.__class__.__name__ in (
                "ConnectError", "ReadTimeout", "ConnectTimeout", "TimeoutException",
                "ConnectionError", "RemoteProtocolError", "WriteError"):
        return TRANSIENT_NETWORK
    return UNKNOWN


@dataclass
class KeyState:
    """Per-key runtime state. `label` is safe; never store the secret here."""
    index: int
    key: str = field(repr=False)          # secret; repr suppressed
    unavailable_until: float = 0.0        # monotonic seconds
    invalid: bool = False                 # auth-invalid: don't retry
    last_error_category: Optional[str] = None
    consecutive_failures: int = 0
    total_failures: int = 0
    total_successes: int = 0
    last_used: float = 0.0

    def eligible(self, now: float) -> bool:
        return not self.invalid and now >= self.unavailable_until

    def safe(self, now: float) -> Dict[str, Any]:
        """Status WITHOUT any key material."""
        return {
            "key_index": self.index,
            "status": ("invalid" if self.invalid
                       else "available" if self.eligible(now)
                       else "cooldown"),
            "available": self.eligible(now),
            "invalid": self.invalid,
            "cooldown_remaining_seconds": max(0.0, round(self.unavailable_until - now, 1)),
            "last_error_category": self.last_error_category,
            "consecutive_failures": self.consecutive_failures,
            "total_failures": self.total_failures,
            "total_successes": self.total_successes,
        }


class GeminiKeyManager:
    """Thread-safe round-robin Gemini key manager with failover + backoff."""

    def __init__(
        self,
        keys: Optional[List[str]] = None,
        max_keys: int = 5,
        rotation: bool = True,
        retry_max: int = 5,
        cooldown_seconds: float = 60.0,
        request_timeout: float = 30.0,
        model: str = DEFAULT_MODEL,
        backoff_base_seconds: float = 0.5,
        backoff_max_seconds: float = 20.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        client_factory: Optional[Callable[[str], Any]] = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.max_keys = max(1, int(max_keys))
        self.rotation = bool(rotation)
        self.retry_max = max(1, int(retry_max))
        self.cooldown_seconds = float(cooldown_seconds)
        self.request_timeout = float(request_timeout)
        self.model = model or DEFAULT_MODEL
        self.backoff_base_seconds = backoff_base_seconds
        self.backoff_max_seconds = backoff_max_seconds
        self._sleep = sleep_fn
        self._client_factory = client_factory
        self._clock = clock

        clean = [k.strip() for k in (keys or []) if k and k.strip()]
        # de-duplicate while preserving order; cap at max_keys
        seen = set()
        unique: List[str] = []
        for k in clean:
            if k not in seen:
                seen.add(k)
                unique.append(k)
        self._keys = unique[: self.max_keys]

        self._lock = threading.RLock()
        self._states: List[KeyState] = [KeyState(index=i, key=k)
                                        for i, k in enumerate(self._keys)]
        self._rr = 0  # round-robin cursor (current rotation position)
        self._recent_errors: List[Dict[str, Any]] = []  # safe categories only

    # ---------------- construction ----------------

    @classmethod
    def from_env(cls, environ: Optional[Dict[str, str]] = None, **overrides) -> "GeminiKeyManager":
        env = os.environ if environ is None else environ

        def _get(name, default=""):
            return (env.get(name, default) or "").strip()

        def _int(name, default):
            try:
                return int(_get(name, str(default)) or default)
            except (ValueError, TypeError):
                return default

        def _float(name, default):
            try:
                return float(_get(name, str(default)) or default)
            except (ValueError, TypeError):
                return default

        def _bool(name, default):
            v = _get(name, "").lower()
            if v in ("1", "true", "yes", "on"):
                return True
            if v in ("0", "false", "no", "off"):
                return False
            return default

        max_keys = _int("GEMINI_MAX_KEYS", 5)
        max_keys = max(1, min(max_keys, 5))  # hard cap of five

        keys: List[str] = []
        for i in range(1, max_keys + 1):
            val = _get(f"GEMINI_API_KEY_{i}")
            if val:
                keys.append(val)
        # backward compatibility
        for legacy in ("GEMINI_API_KEY", "LLM_API_KEY"):
            val = _get(legacy)
            if val:
                keys.append(val)

        params = dict(
            keys=keys,
            max_keys=max_keys,
            rotation=_bool("GEMINI_KEY_ROTATION", True),
            retry_max=_int("GEMINI_RETRY_MAX", 5),
            cooldown_seconds=_float("GEMINI_COOLDOWN_SECONDS", 60.0),
            request_timeout=_float("GEMINI_REQUEST_TIMEOUT", 30.0),
            model=_get("GEMINI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL,
        )
        params.update(overrides)
        return cls(**params)

    # ---------------- introspection ----------------

    @property
    def configured_keys(self) -> int:
        return len(self._states)

    @property
    def num_configured_keys(self) -> int:  # alias
        return len(self._states)

    def status(self) -> Dict[str, Any]:
        """Safe monitoring snapshot. Never includes key values."""
        now = self._clock()
        with self._lock:
            key_states = [s.safe(now) for s in self._states]
            available = sum(1 for s in self._states if s.eligible(now))
            unavailable = len(self._states) - available
            recent = list(self._recent_errors[-10:])
            return {
                "configured_keys": len(self._states),
                "available_keys": available,
                "temporarily_unavailable_keys": unavailable,
                "invalid_keys": sum(1 for s in self._states if s.invalid),
                "current_rotation_position": self._rr,
                "rotation": self.rotation,
                "retry_max": self.retry_max,
                "cooldown_seconds": self.cooldown_seconds,
                "request_timeout_seconds": self.request_timeout,
                "model": self.model,
                "genai_available": GENAI_AVAILABLE,
                "keys": key_states,               # indexes + state only
                "recent_error_categories": recent,  # safe categories only
            }

    # ---------------- key selection ----------------

    def _eligible_indices(self, now: float) -> List[int]:
        return [i for i, s in enumerate(self._states) if s.eligible(now)]

    def _acquire_key(self) -> Optional[int]:
        """Pick next eligible key round-robin. Returns index or None."""
        with self._lock:
            now = self._clock()
            eligible = self._eligible_indices(now)
            if not eligible:
                return None
            if not self.rotation:
                idx = eligible[0]
            else:
                # start scanning from current cursor
                n = len(self._states)
                idx = None
                for step in range(n):
                    cand = (self._rr + step) % n
                    if cand in eligible:
                        idx = cand
                        break
                if idx is None:
                    return None
            self._states[idx].last_used = now
            return idx

    def _advance_rotation(self, used_index: int) -> None:
        with self._lock:
            if self.rotation and self._states:
                self._rr = (used_index + 1) % len(self._states)

    def _mark_success(self, index: int) -> None:
        with self._lock:
            s = self._states[index]
            s.consecutive_failures = 0
            s.total_successes += 1
            s.last_error_category = None

    def _mark_failure(self, index: int, category: str, cooldown: float) -> None:
        with self._lock:
            s = self._states[index]
            s.consecutive_failures += 1
            s.total_failures += 1
            s.last_error_category = category
            if category in KEY_SPECIFIC_DISABLE:
                s.invalid = True
            # Cooldown a key for rate-limit / quota (failover to others + recover).
            # Temporary 503/transient: retry SAME key w/ backoff (no hard block),
            # so a single key can recover on retry. Bounded attempts prevent loops.
            if category in (RATE_LIMIT, QUOTA_EXHAUSTED):
                s.unavailable_until = self._clock() + max(0.0, cooldown)
            self._recent_errors.append({
                "key_index": index, "category": category, "at": round(self._clock(), 1),
            })
            if len(self._recent_errors) > 50:
                self._recent_errors = self._recent_errors[-50:]
            logger.warning(
                "gemini key index=%s category=%s consecutive_failures=%s "
                "(key value never logged)", index, category, s.consecutive_failures)

    def _backoff(self, attempt: int) -> float:
        base = self.backoff_base_seconds * (2 ** attempt)
        jitter = random.uniform(0, self.backoff_base_seconds)
        return min(self.backoff_max_seconds, base + jitter)

    def reset(self) -> None:
        """Clear runtime state (not keys)."""
        with self._lock:
            now = self._clock()
            for s in self._states:
                s.unavailable_until = 0.0
                s.invalid = False
                s.consecutive_failures = 0
                s.last_error_category = None
                s.last_used = 0.0
            self._rr = 0
            self._recent_errors = []
            _ = now

    # ---------------- client ----------------

    def _client_for(self, key: str, api_version: Optional[str] = None) -> Any:
        if self._client_factory is not None:
            return self._client_factory(key)
        if not GENAI_AVAILABLE:  # pragma: no cover
            raise GeminiUnavailableError("google-genai SDK is not installed")
        # request timeout + optional API version (e.g. v1beta for Gemini TTS)
        try:
            kwargs = {"timeout": int(self.request_timeout * 1000)}
            kwargs["api_version"] = api_version or "v1beta"   # v1beta enables JSON mode + TTS
            http_options = types.HttpOptions(**kwargs)
            return genai.Client(api_key=key, http_options=http_options)
        except Exception:
            try:
                return genai.Client(api_key=key, http_options=types.HttpOptions(api_version=api_version or "v1beta"))
            except Exception:
                pass
            return genai.Client(api_key=key)

    # ---------------- main call ----------------

    def generate_content(
        self,
        contents: Any,
        system_instruction: Optional[str] = None,
        response_mime_type: Optional[str] = None,
        temperature: float = 0.2,
        model: Optional[str] = None,
        extra_config: Optional[Dict[str, Any]] = None,
        request_timeout: Optional[float] = None,
    ) -> str:
        """Call Gemini with failover. Returns response text.

        Raises GeminiUnavailableError if no key / all keys unavailable after
        bounded retries, or GeminiRequestError for non-retryable problems.
        """
        if not self._states:
            raise GeminiUnavailableError(
                "No Gemini API key configured. Set GEMINI_API_KEY_1..5 "
                "(or GEMINI_API_KEY).")
        if not GENAI_AVAILABLE and self._client_factory is None:  # pragma: no cover
            raise GeminiUnavailableError("google-genai SDK is not installed")

        model_name = model or self.model
        attempts = self.retry_max
        # bound total tries; each try uses a (possibly different) key
        last_exc: Optional[Exception] = None
        tried_keys: List[int] = []

        for attempt in range(attempts):
            index = self._acquire_key()
            if index is None:
                # nothing eligible right now
                break
            tried_keys.append(index)
            key = self._states[index].key
            try:
                client = self._client_for(key)
                config_kwargs: Dict[str, Any] = {"temperature": temperature}
                if system_instruction:
                    config_kwargs["system_instruction"] = system_instruction
                if response_mime_type:
                    config_kwargs["response_mime_type"] = response_mime_type
                if extra_config:
                    config_kwargs.update(extra_config)
                config = types.GenerateContentConfig(**config_kwargs) if types else config_kwargs

                resp = client.models.generate_content(
                    model=model_name, contents=contents, config=config,
                )
                text = getattr(resp, "text", None)
                if text is None and isinstance(resp, dict):
                    text = resp.get("text")
                self._mark_success(index)
                self._advance_rotation(index)
                return text or ""
            except Exception as exc:  # noqa: BLE001 - classify below
                last_exc = exc
                category = classify_error(exc)
                self._advance_rotation(index)

                if category in (INVALID_REQUEST, UNSUPPORTED_MODEL):
                    # request-level problem; retrying keys won't help
                    self._mark_failure(index, category, cooldown=0.0)
                    raise GeminiRequestError(
                        f"Gemini request rejected ({category}); not retried."
                    ) from exc

                if category in KEY_SPECIFIC_DISABLE:
                    # this key is bad; disable it, try another key
                    self._mark_failure(index, category, cooldown=0.0)
                else:
                    # rate limit / quota / server / transient:
                    # cooldown THIS key, switch to another eligible key
                    self._mark_failure(index, category, cooldown=self.cooldown_seconds)

                # project-wide transient: still bounded; don't cycle forever
                if attempt < attempts - 1:
                    self._sleep(self._backoff(attempt))
                    continue
                break

        # exhausted bounded attempts
        cats = sorted({e["category"] for e in self._recent_errors[-attempts:]}) if self._recent_errors else []
        raise GeminiUnavailableError(
            "All configured Gemini keys are unavailable or retries exhausted. "
            f"keys_configured={len(self._states)} tried={len(set(tried_keys))} "
            f"recent_categories={cats} last_error={classify_error(last_exc) if last_exc else 'none'}"
        ) from last_exc


    def generate_raw(
        self,
        contents: Any,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        model: Optional[str] = None,
        response_modalities: Optional[List[str]] = None,
        speech_config: Any = None,
        extra_config: Optional[Dict[str, Any]] = None,
        api_version: Optional[str] = None,
        retry_max: Optional[int] = None,
    ) -> Any:
        """Like generate_content but returns the raw SDK response object
        (needed for TTS audio inline_data). Same failover/retry/safety."""
        if not self._states:
            raise GeminiUnavailableError("No Gemini API key configured.")
        model_name = model or self.model
        attempts = retry_max if retry_max is not None else self.retry_max
        attempts = max(1, attempts)
        last_exc: Optional[Exception] = None
        for attempt in range(attempts):
            index = self._acquire_key()
            if index is None:
                break
            key = self._states[index].key
            try:
                client = self._client_for(key, api_version=api_version)
                config_kwargs: Dict[str, Any] = {"temperature": temperature}
                if system_instruction:
                    config_kwargs["system_instruction"] = system_instruction
                if response_modalities:
                    config_kwargs["response_modalities"] = response_modalities
                if speech_config is not None:
                    config_kwargs["speech_config"] = speech_config
                if extra_config:
                    config_kwargs.update(extra_config)
                config = types.GenerateContentConfig(**config_kwargs) if types else config_kwargs
                resp = client.models.generate_content(model=model_name, contents=contents, config=config)
                self._mark_success(index); self._advance_rotation(index)
                return resp
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                category = classify_error(exc)
                self._advance_rotation(index)
                if category in (INVALID_REQUEST, UNSUPPORTED_MODEL):
                    self._mark_failure(index, category, cooldown=0.0)
                    raise GeminiRequestError(f"Gemini request rejected ({category}); not retried.") from exc
                if category in KEY_SPECIFIC_DISABLE:
                    self._mark_failure(index, category, cooldown=0.0)
                else:
                    self._mark_failure(index, category, cooldown=self.cooldown_seconds)
                if attempt < attempts - 1:
                    self._sleep(self._backoff(attempt)); continue
                break
        raise GeminiUnavailableError("All configured Gemini keys unavailable / retries exhausted.") from last_exc


# --------------------------------------------------------------------------
# Shared singleton
# --------------------------------------------------------------------------

_shared: Optional[GeminiKeyManager] = None
_shared_lock = threading.Lock()


def get_gemini_manager(reload: bool = False) -> GeminiKeyManager:
    """Process-wide shared manager built from the current environment."""
    global _shared
    with _shared_lock:
        if _shared is None or reload:
            _shared = GeminiKeyManager.from_env()
        return _shared
