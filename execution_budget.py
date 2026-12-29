MAX_RESOLVER_CALLS = 32


def validate_query_budget_limit(value):
    if (
        type(value) is not int
        or not 1 <= value <= MAX_RESOLVER_CALLS
    ):
        raise ValueError('Invalid query resolver budget')
    return value


class ResolverBudgetExceeded(RuntimeError):
    """The request has exhausted its resolver budget."""


class ResolverBudget:

    def __init__(self, max_calls):
        if type(max_calls) is not int or max_calls <= 0:
            raise ValueError("Invalid resolver budget")

        self._max_calls = max_calls
        self._used = 0

    @property
    def used(self):
        return self._used

    @property
    def remaining(self):
        return self._max_calls - self._used

    def claim(self):
        if self.remaining <= 0:
            raise ResolverBudgetExceeded(
                "Resolver budget exhausted"
            )

        self._used += 1


class ResolverBudgetMiddleware:

    def __init__(self, budget):
        self.budget = budget

    def resolve(self, next_, root, info, **kwargs):
        self.budget.claim()
        return next_(root, info, **kwargs)
