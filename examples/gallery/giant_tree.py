"""Request 6 (vague): "A giant tree." Direct mode. Choices: a 45-block oak with a flared,
rooted trunk and a lumpy crown, on a mossy patch with rocks."""
from _common import recipe, run


def make_giant_tree():
    return recipe("giant-tree")(height=45, kind="oak", seed=12)


if __name__ == "__main__":
    run(make_giant_tree, "giant_tree")
