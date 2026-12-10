"""Request 3 (precise): "A stone arch bridge spanning 24 blocks over a river, 5 wide,
lanterns every 6 blocks." Direct mode, the bridge recipe with exactly these numbers."""
from _common import recipe, run


def make_stone_bridge():
    return recipe("bridge")(span=24, width=5, height=9, arches=3, seed=5)


if __name__ == "__main__":
    run(make_stone_bridge, "stone_bridge")
