from .diff import make_diff
from .patch import PatchError, apply_diff

__all__ = ["make_diff", "apply_diff", "PatchError"]
