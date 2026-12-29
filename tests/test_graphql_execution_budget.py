import unittest
from unittest.mock import patch

from graphql_api import execute_query
from security_core import SecurityCore


class GraphQLExecutionBudgetTests(unittest.TestCase):

    def setUp(self):
        self.core = SecurityCore()

    def test_exact_budget_allowed(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 2):
            result = execute_query(
                self.core, "{ health service }"
            )

        self.assertNotIn("errors", result)
        self.assertEqual(result["data"]["health"], "ok")

    def test_exhaustion_returns_safe_error(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            result = execute_query(
                self.core, "{ health service }"
            )

        error = result["errors"][0]

        self.assertEqual(error["message"], "Invalid request")
        self.assertIn("reference", error["extensions"])
        self.assertNotIn("Resolver budget exhausted", str(result))

    def test_exhaustion_prevents_core_access(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            with patch.object(self.core, "read_profile") as resolver:
                result = execute_query(
                    self.core, "{ health me { username } }"
                )

        resolver.assert_not_called()
        self.assertIn("errors", result)

    def test_budget_resets_for_each_request(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            for _ in range(3):
                result = execute_query(
                    self.core, "{ health }"
                )

                self.assertNotIn("errors", result)

    def test_invalid_query_rejected_before_budget(self):
        with patch("graphql_api.ResolverBudget") as budget:
            result = execute_query(
                self.core, "{ unknownField }"
            )

        budget.assert_not_called()
        self.assertIn("errors", result)

    def test_introspection_calls_count_toward_budget(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 4):
            result = execute_query(
                self.core,
                "{ __schema { types { name } } }"
            )

        self.assertIn("errors", result)

        for error in result["errors"]:
            self.assertEqual(
                error["message"], "Invalid request"
            )

    def test_existing_mutation_behavior_preserved(self):
        token = self.core.sessions.create("alice")

        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            result = execute_query(
                self.core,
                'mutation { changeVisibility('
                'recordId: "workout-1", visibility: PUBLIC)'
                '{ visibility } }',
                token
            )

        self.assertNotIn("errors", result)
        self.assertEqual(
            result["data"]["changeVisibility"]["visibility"],
            "public"
        )

    def test_default_budget_limits_introspection(self):
        from execution_budget import ResolverBudget

        budget = ResolverBudget(32)

        with patch(
            "graphql_api.ResolverBudget",
            return_value=budget
        ) as factory:
            result = execute_query(
                self.core,
                "{ __schema { types { name kind description } } }"
            )

        factory.assert_called_once_with(32)
        self.assertIn("errors", result)
        self.assertEqual(budget.used, 32)
        self.assertEqual(budget.remaining, 0)

    def test_aliases_consume_separate_budget_units(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            result = execute_query(
                self.core,
                "{ first: health second: health }"
            )

        self.assertIn("errors", result)
        self.assertEqual(
            result["errors"][0]["path"],
            ["second"]
        )

    def test_skipped_field_does_not_consume_budget(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            result = execute_query(
                self.core,
                "{ health service @skip(if: true) }"
            )

        self.assertNotIn("errors", result)
        self.assertEqual(result["data"], {"health": "ok"})

    def test_merged_fields_resolve_once(self):
        with patch("graphql_api.MAX_RESOLVER_CALLS", 1):
            result = execute_query(
                self.core, "{ health health }"
            )

        self.assertNotIn("errors", result)
        self.assertEqual(result["data"], {"health": "ok"})
