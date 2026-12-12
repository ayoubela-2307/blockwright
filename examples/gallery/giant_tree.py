"""Request 6 (vague): "A giant tree." Direct mode, the giant tree recipe. Choices: a 46-block
oak with crawling roots and forked boughs, mossy ground, ordinary trees around it for scale."""
from _common import recipe, run


def make_giant_tree():
    return recipe("giant-tree")(height=46, kind="oak", seed=5)


if __name__ == "__main__":
    run(make_giant_tree, "giant_tree")
