"""Deterministic noise (integer hashing only: same values on every platform)."""
import math

_M32 = 0xFFFFFFFF


def _hash(x: int, y: int, z: int, seed: int) -> int:
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 144665) & _M32
    h = ((h ^ (h >> 13)) * 1274126177) & _M32
    h ^= h >> 16
    h = (h * 2246822519) & _M32
    h ^= h >> 13
    return h


def hash01(x: int, y: int, z: int, seed: int = 0) -> float:
    """White noise in [0, 1) for an integer cell."""
    return _hash(int(x), int(y), int(z), int(seed)) / 4294967296.0


def _fade(t: float) -> float:
    return t * t * (3 - 2 * t)


_CELLS = {}
_CELLS_MAX = 100000


def _cell(x0: int, y0: int, z0: int, seed: int) -> tuple:
    """The 8 corner values of a lattice cell, cached."""
    key = (x0, y0, z0, seed)
    c = _CELLS.get(key)
    if c is None:
        if len(_CELLS) >= _CELLS_MAX:
            _CELLS.clear()
        x1, y1, z1 = x0 + 1, y0 + 1, z0 + 1
        d = 4294967296.0
        c = (_hash(x0, y0, z0, seed) / d, _hash(x1, y0, z0, seed) / d,
             _hash(x0, y1, z0, seed) / d, _hash(x1, y1, z0, seed) / d,
             _hash(x0, y0, z1, seed) / d, _hash(x1, y0, z1, seed) / d,
             _hash(x0, y1, z1, seed) / d, _hash(x1, y1, z1, seed) / d)
        _CELLS[key] = c
    return c


def value_noise3(x: float, y: float, z: float, scale: float, seed: int = 0) -> float:
    """Smooth noise in [0, 1); features are about `scale` blocks wide."""
    scale = max(scale, 1e-6)
    fx, fy, fz = x / scale, y / scale, z / scale
    x0, y0, z0 = math.floor(fx), math.floor(fy), math.floor(fz)
    tx, ty, tz = fx - x0, fy - y0, fz - z0
    tx, ty, tz = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty), tz * tz * (3 - 2 * tz)
    c000, c100, c010, c110, c001, c101, c011, c111 = _cell(x0, y0, z0, int(seed))
    x00 = c000 + (c100 - c000) * tx
    x10 = c010 + (c110 - c010) * tx
    x01 = c001 + (c101 - c001) * tx
    x11 = c011 + (c111 - c011) * tx
    a = x00 + (x10 - x00) * ty
    b = x01 + (x11 - x01) * ty
    v = a + (b - a) * tz
    return v if v < 0.9999999 else 0.9999999


def fbm2(x: float, z: float, scale: float, octaves: int = 4, seed: int = 0) -> float:
    """Fractal 2D noise in [0, 1) for terrain heights."""
    total = norm = 0.0
    amp, freq = 1.0, 1.0
    for i in range(max(1, octaves)):
        total += amp * value_noise3(x * freq, 0, z * freq, scale, seed + 101 * i)
        norm += amp
        amp *= 0.5
        freq *= 2.0
    return min(total / norm, 0.9999999)
