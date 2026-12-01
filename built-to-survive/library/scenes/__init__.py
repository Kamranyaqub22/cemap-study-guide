"""Scene builders, looked up by the script's "scene" name. Importing a module registers its scenes."""
from library.scenes import lighthouse  # noqa: F401
from library.scenes.lighthouse import REGISTRY  # noqa: F401
