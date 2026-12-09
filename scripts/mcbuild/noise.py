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


def value_noise3(x: float, y: float, z: float, scale: float, seed: int = 0) -> float:
    """Smooth noise in [0, 1); features are about `scale` blocks wide."""
    scale = max(scale, 1e-6)
    fx, fy, fz = x / scale, y / scale, z / scale
    x0, y0, z0 = math.floor(fx), math.floor(fy), math.floor(fz)
    tx, ty, tz = _fade(fx - x0), _fade(fy - y0), _fade(fz - z0)

    def lerp(a, b, t):
        return a + (b - a) * t

    c = [[[hash01(x0 + i, y0 + j, z0 + k, seed) for k in (0, 1)] for j in (0, 1)] for i in (0, 1)]
    x00 = lerp(c[0][0][0], c[1][0][0], tx)
    x10 = lerp(c[0][1][0], c[1][1][0], tx)
    x01 = lerp(c[0][0][1], c[1][0][1], tx)
    x11 = lerp(c[0][1][1], c[1][1][1], tx)
    v = lerp(lerp(x00, x10, ty), lerp(x01, x11, ty), tz)
    return min(v, 0.9999999)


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
