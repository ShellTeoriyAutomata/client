"""Built-in exercise available before a teacher publishes an update."""

from .admin import DEFAULT, variant
from .sdk import practice_module

pushdown_lab = practice_module((variant(DEFAULT),), time_limit_seconds=DEFAULT.seconds)
