import unittest
from unittest.mock import Mock

from execution_budget import (
    ResolverBudget,
    ResolverBudgetExceeded,
    ResolverBudgetMiddleware
)


class ResolverBudgetMiddlewareTests(unittest.TestCase):

    def test_budget_claimed_before_resolver(self):
        budget = ResolverBudget(2)
        middleware = ResolverBudgetMiddleware(budget)

        def resolver(root, info):
            self.assertEqual(budget.used, 1)
            return "ok"

        self.assertEqual(
            middleware.resolve(resolver, None, None),
            "ok"
        )

    def test_arguments_forwarded(self):
        middleware = ResolverBudgetMiddleware(
            ResolverBudget(1)
        )
        resolver = Mock(return_value="ok")
        root = object()
        info = object()

        result = middleware.resolve(
            resolver, root, info, recordId="workout-1"
        )

        self.assertEqual(result, "ok")
        resolver.assert_called_once_with(
            root, info, recordId="workout-1"
        )

    def test_exhaustion_prevents_resolver_call(self):
        budget = ResolverBudget(1)
        budget.claim()

        middleware = ResolverBudgetMiddleware(budget)
        resolver = Mock()

        with self.assertRaises(ResolverBudgetExceeded):
            middleware.resolve(resolver, None, None)

        resolver.assert_not_called()

    def test_failed_resolver_still_consumes_budget(self):
        budget = ResolverBudget(2)
        middleware = ResolverBudgetMiddleware(budget)
        resolver = Mock(side_effect=RuntimeError("Failure"))

        with self.assertRaises(RuntimeError):
            middleware.resolve(resolver, None, None)

        self.assertEqual(budget.used, 1)

    def test_separate_middleware_budgets(self):
        first = ResolverBudgetMiddleware(ResolverBudget(1))
        second = ResolverBudgetMiddleware(ResolverBudget(1))

        first.resolve(Mock(), None, None)

        self.assertEqual(first.budget.remaining, 0)
        self.assertEqual(second.budget.remaining, 1)
