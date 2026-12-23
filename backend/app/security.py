"""Password hashing (scrypt), opaque session tokens, and login rate limiting.

Pure standard library — no extra dependencies required.
"""

from collections import defaultdict, deque
import hashlib
import hmac
import secrets
import time
from threading import Lock

_SCRYPT_N = 1 << 14  # 16384 (memory-hard, OWASP-recommended baseline)
_SCRYPT_R = 8
_SCRYPT_P = 1
_DK_LEN = 32
_SALT_LEN = 16


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(_SALT_LEN)
    digest = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_DK_LEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n_str, r_str, p_str, salt_hex, expected_hex = stored_hash.split("$")
        if scheme != "scrypt":
            return False
        n, r, p = int(n_str), int(r_str), int(p_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except (ValueError, TypeError):
        return False

    actual = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=n,
        r=r,
        p=p,
        dklen=len(expected),
    )
    return hmac.compare_digest(expected, actual)


# Used on unknown-user logins so response timing matches real-user verification.
_DUMMY_HASH = hash_password("carve-dummy-password-0")


def dummy_verify(password: str) -> None:
    verify_password(password, _DUMMY_HASH)


def new_session_token() -> str:
    return secrets.token_urlsafe(32)


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class LoginRateLimiter:
    """Sliding-window in-memory throttle for failed login attempts."""

    def __init__(self, max_attempts: int = 10, window_seconds: int = 300):
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, dq: deque[float], now: float) -> None:
        cutoff = now - self._window_seconds
        while dq and dq[0] <= cutoff:
            dq.popleft()

    def is_blocked(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            dq = self._attempts.get(key)
            if not dq:
                return False
            self._prune(dq, now)
            return len(dq) >= self._max_attempts

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            dq = self._attempts[key]
            self._prune(dq, now)
            dq.append(now)

    def clear(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)
