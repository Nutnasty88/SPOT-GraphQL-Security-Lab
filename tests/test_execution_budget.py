import unittest

from execution_budget import (
    ResolverBudget,
    ResolverBudgetExceeded
)


class ResolverBudgetTests(unittest.TestCase):

    def test_initial_state(self):
        budget = ResolverBudget(3)
        self.assertEqual(budget.used, 0)
        self.assertEqual(budget.remaining, 3)

    def test_claim_consumes_budget(self):
        budget = ResolverBudget(3)
        budget.claim()
        self.assertEqual(budget.used, 1)
        self.assertEqual(budget.remaining, 2)

    def test_exact_limit_allowed(self):
        budget = ResolverBudget(2)
        budget.claim()
        budget.claim()
        self.assertEqual(budget.remaining, 0)

    def test_exhausted_budget_rejected(self):
        budget = ResolverBudget(1)
        budget.claim()

        with self.assertRaises(ResolverBudgetExceeded):
            budget.claim()

    def test_rejection_preserves_counter(self):
        budget = ResolverBudget(1)
        budget.claim()

        for _ in range(3):
            with self.assertRaises(ResolverBudgetExceeded):
                budget.claim()

        self.assertEqual(budget.used, 1)

    def test_request_isolation(self):
        first = ResolverBudget(1)
        second = ResolverBudget(1)
        first.claim()

        self.assertEqual(first.remaining, 0)
        self.assertEqual(second.remaining, 1)

    def test_invalid_configuration_rejected(self):
        for limit in [0, -1, True, False, None, "5", 1.5]:
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    ResolverBudget(limit)
