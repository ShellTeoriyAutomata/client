from unittest import TestCase

from pushdown_lab.model import Action, simulate


def address(word: str):
    letters = frozenset("Мира")
    digits = frozenset("0123456789")
    return simulate(
        alphabet=letters | digits | frozenset("ул.дкв, "),
        classes={"B": letters, "D": digits},
        template="ул. BBBB, д. DD, кв. DD",
        word=word,
    )


class AutomatonTest(TestCase):
    def test_address_acceptance(self):
        word = "ул. Мира, д. 12, кв. 34"
        trace = address(word)
        self.assertTrue(trace.accepted)
        self.assertEqual(trace.steps[0].before.top, "Z0")
        self.assertEqual(trace.steps[0].after.top, "D")
        self.assertEqual(trace.steps[len(word)].after.top, "у")
        self.assertEqual("".join(step.consumed or "" for step in trace.steps), word)
        self.assertEqual(trace.steps[-1].after.top, "Z0")

    def test_wrong_character_preserves_configuration(self):
        last = address("ул. 1ира, д. 12, кв. 34").steps[-1]
        self.assertEqual(last.action, Action.MISMATCH)
        self.assertEqual(last.before.stack, last.after.stack)
        self.assertEqual(last.after.input_offset, 4)
        self.assertEqual(last.after.top, "B")

    def test_length_boundaries(self):
        word = "ул. Мира, д. 12, кв. 34"
        for candidate, action, top in (
            (word[:-1], Action.INPUT_SHORT, "D"),
            (word + "5", Action.INPUT_LONG, "Z0"),
        ):
            with self.subTest(action=action):
                trace = address(candidate)
                self.assertFalse(trace.accepted)
                self.assertEqual(trace.steps[-1].action, action)
                self.assertEqual(trace.steps[-1].after.top, top)

    def test_outside_alphabet_is_invalid_input(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            address("ул. Mира, д. 12, кв. 34")

    def test_empty_word_and_literal_underscore(self):
        for word, action in (("", Action.INPUT_SHORT), ("_", Action.ACCEPT)):
            with self.subTest(word=word):
                trace = simulate(alphabet=frozenset("_"), classes={}, template="_", word=word)
                self.assertEqual(trace.steps[-1].action, action)

    def test_undeclared_template_symbol(self):
        with self.assertRaisesRegex(ValueError, "declared"):
            simulate(alphabet=frozenset("а"), classes={}, template="B", word="а")
