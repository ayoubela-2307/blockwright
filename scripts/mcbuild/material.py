"""Block specs: a state string, a Material, or any callable (x, y, z) -> state."""
import bisect
from typing import Callable, List, Sequence, Tuple, Union

from .blockstate import normalize
from .noise import _hash, hash01, value_noise3

StateFn = Callable[[int, int, int], str]


def _weighted(blocks) -> List[Tuple[str, float]]:
    out = []
    for item in blocks:
        if isinstance(item, str):
            out.append((normalize(item), 1.0))
        else:
            state, weight = item
            out.append((normalize(state), float(weight)))
    if not out or any(w <= 0 for _, w in out):
        raise ValueError("a Material needs at least one block and positive weights")
    total = sum(w for _, w in out)
    acc, table = 0.0, []
    for state, w in out:
        acc += w / total
        table.append((state, acc))
    return table


def _raw(noise: float, speckle: float, grain: float) -> float:
    return (1 - grain) * noise + grain * speckle


_QUANTILES = {}


def _quantiles(scale: float, grain: float) -> List[float]:
    """Measured distribution of the raw mix at integer block positions for this
    clump scale and grain (computed once for each, deterministically)."""
    if (scale, grain) not in _QUANTILES:
        samples = []
        for i in range(8192):
            x = int(hash01(i, 1, 0, 515) * 4096) - 2048
            y = int(hash01(i, 2, 0, 515) * 512) - 256
            z = int(hash01(i, 3, 0, 515) * 4096) - 2048
            samples.append(_raw(value_noise3(x, y, z, scale, 99991), hash01(x, y, z, 424242), grain))
        _QUANTILES[(scale, grain)] = sorted(samples)
    return _QUANTILES[(scale, grain)]


def _to_uniform(raw: float, scale: float, grain: float = 0.25) -> float:
    """Map a raw mix value through its measured distribution so block weights
    come out as asked."""
    q = _quantiles(scale, grain)
    i = bisect.bisect_left(q, raw)
    return min(i / len(q), 0.9999999)


def _mix(seed: int, salt: int) -> int:
    """Combine a seed and a salt so different (seed, salt) pairs never collide in practice."""
    return (seed * 0x9E3779B1 + salt * 0x85EBCA77 + 0x165667B1) & 0x7FFFFFFF


def _pick(table, v: float) -> str:
    for state, edge in table:
        if v < edge:
            return state
    return table[-1][0]


class Material:
    """A textured mix of blocks.

    blocks:   ["stone", "andesite"] or [("stone", 3), ("andesite", 1)]
    scale:    size of the clumps in blocks (noise).
    grain:    0 to 1, how many lone blocks are scattered over the clumps. Low values read as worn
              masonry, high ones as confetti.
    gradient: (y_bottom, y_top, bottom_blocks) -- below y_top the mix shifts
              towards bottom_blocks, fully at y_bottom (moss at the foot of a wall...).
    """

    def __init__(self, blocks: Sequence, scale: float = 3.0, seed: int = 0, gradient=None, grain: float = 0.25):
        self.table = _weighted(blocks)
        self.scale, self.grain = scale, min(1.0, max(0.0, grain))
        self.seed = seed
        self._q = None
        self.gradient = None
        if gradient is not None:
            y_bottom, y_top, bottom_blocks = gradient
            self.gradient = (y_bottom, y_top, _weighted(bottom_blocks))

    def _value(self, x, y, z, salt: int) -> float:
        """Clumpy-but-speckled value with a uniform distribution on [0, 1)."""
        s = _mix(self.seed, salt)
        raw = _raw(value_noise3(x, y, z, self.scale, s), _hash(int(x), int(y), int(z), s ^ 0x5BD1E995) / 4294967296.0, self.grain)
        q = self._q
        if q is None:
            q = self._q = _quantiles(self.scale, self.grain)
        i = bisect.bisect_left(q, raw)
        return min(i / len(q), 0.9999999)

    def __call__(self, x: int, y: int, z: int) -> str:
        if self.gradient is None and len(self.table) == 1:
            return self.table[0][0]
        if self.gradient is not None:
            y_bottom, y_top, bottom = self.gradient
            span = max(y_top - y_bottom, 1e-9)
            t = min(1.0, max(0.0, (y_top - y) / span))
            if t > 0 and self._value(x, y, z, 7) < t:
                return _pick(bottom, self._value(x, y, z, 31))
        return _pick(self.table, self._value(x, y, z, 0))

    def __repr__(self):
        return f"Material({[s for s, _ in self.table]})"


Spec = Union[str, Material, StateFn]


def resolve(spec) -> StateFn:
    """Turn a block spec into a function (x, y, z) -> normalized state."""
    if isinstance(spec, str):
        state = normalize(spec)
        return lambda x, y, z: state
    if isinstance(spec, Material):
        return spec                      # already returns normalized states
    if isinstance(spec, (list, tuple)) and spec:
        return Material(list(spec))      # a plain list of blocks is a mix
    if callable(spec):
        cache = {}

        def fn(x, y, z):
            raw = spec(x, y, z)
            if raw not in cache:
                cache[raw] = normalize(raw)
            return cache[raw]
        return fn
    raise TypeError(f"not a block spec: {spec!r} (use a state string, a Material or a function)")
