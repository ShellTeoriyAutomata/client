"""Deterministic pushdown model for the lab's template-matching exercise."""

from dataclasses import dataclass
from enum import Enum
from typing import Mapping


class Action(str, Enum):
    LOAD = "load"
    BEGIN = "begin"
    POP = "pop"
    ACCEPT = "accept"
    INPUT_SHORT = "input-short"
    INPUT_LONG = "input-long"
    MISMATCH = "mismatch"


@dataclass(frozen=True)
class Configuration:
    state: str
    input_offset: int
    # The top is on the left. The bottom marker is implicit.
    stack: tuple[str, ...]

    @property
    def top(self) -> str:
        return self.stack[0] if self.stack else "Z0"


@dataclass(frozen=True)
class Step:
    before: Configuration
    after: Configuration
    action: Action
    consumed: str | None = None


@dataclass(frozen=True)
class Trace:
    steps: tuple[Step, ...]

    @property
    def accepted(self) -> bool:
        return self.steps[-1].action is Action.ACCEPT


def _is_class(symbol: str) -> bool:
    return len(symbol) == 1 and "A" <= symbol <= "Z"


def simulate(
    *, alphabet: frozenset[str], classes: Mapping[str, frozenset[str]],
    template: str, word: str,
) -> Trace:
    """Trace one word using explicit, already resolved character sets."""
    if any(len(symbol) != 1 or symbol.isascii() and symbol.isalpha() for symbol in alphabet):
        raise ValueError("The terminal alphabet must contain single non-Latin symbols.")
    for name, members in classes.items():
        if not _is_class(name) or not members or not members <= alphabet:
            raise ValueError(f"Invalid symbol class: {name!r}.")
    if not template or set(template) - (alphabet | classes.keys()):
        raise ValueError("The template must contain only declared symbols.")
    if set(word) - alphabet:
        raise ValueError("The input uses symbols outside the terminal alphabet.")

    current = Configuration("q0", 0, ())
    steps: list[Step] = []

    for token in reversed(template):
        following = Configuration("q1", 0, (token, *current.stack))
        steps.append(Step(current, following, Action.LOAD))
        current = following

    following = Configuration("q2", 0, current.stack)
    steps.append(Step(current, following, Action.BEGIN))
    current = following

    for offset, token in enumerate(template):
        if offset == len(word):
            return _finish(steps, current, Action.INPUT_SHORT)
        symbol = word[offset]
        matches = symbol in classes[token] if token in classes else symbol == token
        if not matches:
            return _finish(steps, current, Action.MISMATCH)
        following = Configuration(f"q{offset + 3}", offset + 1, current.stack[1:])
        steps.append(Step(current, following, Action.POP, symbol))
        current = following
    return _finish(steps, current, Action.INPUT_LONG if len(word) > len(template) else Action.ACCEPT)


def _finish(steps: list[Step], current: Configuration, action: Action) -> Trace:
    final_state = "qf" if action is Action.ACCEPT else "qerr"
    following = Configuration(final_state, current.input_offset, current.stack)
    return Trace((*steps, Step(current, following, action)))
