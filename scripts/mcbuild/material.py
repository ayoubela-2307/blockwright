"""Block specs: a state string, a Material, or any callable (x, y, z) -> state."""
import bisect
from typing import Callable, List, Sequence, Tuple, Union

from .blockstate import normalize
from .noise import hash01, value_noise3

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


def _raw(noise: float, speckle: float) -> float:
    return 0.5 * noise + 0.5 * speckle


_QUANTILES: List[float] = []


def _to_uniform(raw: float) -> float:
    """Map a raw mix value through its measured distribution (computed once,
    deterministically), so block weights come out as asked."""
    if not _QUANTILES:
        samples = sorted(_raw(value_noise3(i * 0.37, i * 0.11, i * 0.53, 3.0, 99991),
                              hash01(i, 7, 13, 424242)) for i in range(8192))
        _QUANTILES.extend(samples)
    i = bisect.bisect_left(_QUANTILES, raw)
    return min(i / len(_QUANTILES), 0.9999999)


def _pick(table, v: float) -> str:
    for state, edge in table:
        if v < edge:
            return state
    return table[-1][0]


class Material:
    """A textured mix of blocks.

    blocks:   ["stone", "andesite"] or [("stone", 3), ("andesite", 1)]
    scale:    size of the clumps in blocks (noise); speckle is mixed in.
    gradient: (y_bottom, y_top, bottom_blocks) -- below y_top the mix shifts
              towards bottom_blocks, fully at y_bottom (moss at the foot of a wall...).
    """

    def __init__(self, blocks: Sequence, scale: float = 3.0, seed: int = 0, gradient=None):
        self.table = _weighted(blocks)
        self.scale = scale
        self.seed = seed
        self.gradient = None
        if gradient is not None:
            y_bottom, y_top, bottom_blocks = gradient
            self.gradient = (y_bottom, y_top, _weighted(bottom_blocks))

    def _value(self, x, y, z, salt: int) -> float:
        """Clumpy-but-speckled value with a uniform distribution on [0, 1)."""
        raw = _raw(value_noise3(x, y, z, self.scale, self.seed + salt),
                   hash01(x, y, z, self.seed + salt + 1013))
        return _to_uniform(raw)

    def __call__(self, x: int, y: int, z: int) -> str:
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
    if callable(spec):
        cache = {}

        def fn(x, y, z):
            raw = spec(x, y, z)
            if raw not in cache:
                cache[raw] = normalize(raw)
            return cache[raw]
        return fn
    raise TypeError(f"not a block spec: {spec!r} (use a state string, a Material or a function)")
