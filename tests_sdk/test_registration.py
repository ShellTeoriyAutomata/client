from unittest import IsolatedAsyncioTestCase

from server.sdk import PracticeInput, SubmissionInput, register_labs

from pushdown_lab.sdk import LAB_ID, VERSION, Variant, practice_module


class RegistrationTest(IsolatedAsyncioTestCase):
    async def test_result_uses_private_snapshot_and_preserves_student_answer(self):
        module = practice_module(
            (Variant("1", frozenset("12."), {"D": frozenset("12")}, "D.D", "1.2"),),
            time_limit_seconds=1200,
        )
        policy = register_labs([module])[LAB_ID].attempt_policy
        issue = policy.issue_practice("1")
        self.assertNotIn("outcome", issue.assignment.condition)
        self.assertEqual(issue.assignment.stages, ["recognition"])
        snapshot = PracticeInput(issue.evaluation, "recognition", (), True, "easy")

        wrong = await policy.evaluate(SubmissionInput(VERSION, "1", {"outcome": "mismatch"}, snapshot))
        self.assertFalse(wrong.accepted)
        self.assertTrue(wrong.practice.fields[0].failed)
        self.assertEqual(wrong.practice.details, {})

        right = await policy.evaluate(SubmissionInput(VERSION, "1", {"outcome": "accept"}, snapshot))
        self.assertTrue(right.accepted)
        self.assertEqual(right.practice.accepted_answers, {"outcome": "accept"})
