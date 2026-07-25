"""Caché simple en memoria para no gastar cuota diaria de las APIs gratis
consultando lo mismo varias veces el mismo día (por ejemplo, si corrés
/partidos más de una vez)."""

import functools
import time

_store: dict[tuple, tuple[float, object]] = {}


def cached(ttl_seconds: int):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = (func.__module__, func.__name__, args, tuple(sorted(kwargs.items())))
            now = time.time()
            if key in _store:
                expires_at, value = _store[key]
                if now < expires_at:
                    return value
            value = func(*args, **kwargs)
            _store[key] = (now + ttl_seconds, value)
            return value

        return wrapper

    return decorator
