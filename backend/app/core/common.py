from datetime import UTC, datetime
from threading import RLock
from uuid import uuid4

locks = [RLock() for _ in range(97)]


def user_lock(owner):
    return locks[hash(owner) % len(locks)]


def uid():
    return uuid4().hex


def now():
    return datetime.now(UTC).isoformat(timespec="microseconds")
