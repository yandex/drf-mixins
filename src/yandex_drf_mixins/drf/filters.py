from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from django.db.models import F, QuerySet
from django.db.models.expressions import Combinable
from rest_framework.filters import OrderingFilter
from rest_framework.request import Request
from rest_framework.views import APIView


def _split_field(term: str) -> tuple[str, str | None]:
    name, separator, suffix = term.rpartition("[")
    if separator and suffix in ("nulls_first]", "nulls_last]"):
        return name, suffix[:-1]
    return term, None


def _ordering_term(term: str | Combinable, policies: Mapping[str, str]) -> str | Combinable:
    if not isinstance(term, str):
        return term

    field, explicit_policy = _split_field(term.removeprefix("-"))
    policy = explicit_policy or policies.get(field)
    if policy is None:
        return term
    order = F(field).desc if term.startswith("-") else F(field).asc
    return order(**{policy: True})


class NullsFirstLastOrderingFilter(OrderingFilter):
    """Apply [nulls_first] and [nulls_last] from view configuration to ORM ordering."""

    def get_valid_fields(
        self, queryset: QuerySet, view: APIView, context: Mapping[str, Any] | None = None
    ) -> list[tuple[str, str]]:
        fields = super().get_valid_fields(queryset, view, context or {})
        result = []
        for key, label in fields:
            name, _ = _split_field(key)
            result.append((name, name if label == key else label))
        return result

    def get_template_context(self, request: Request, queryset: QuerySet, view: APIView) -> dict[str, Any]:
        context = super().get_template_context(request, queryset, view)
        if isinstance(current := context["current"], str):
            context["current"], _ = _split_field(current)
        return context

    def filter_queryset(self, request: Request, queryset: QuerySet, view: APIView) -> QuerySet:
        ordering = self.get_ordering(request, queryset, view)
        if not ordering:
            return queryset

        declared = getattr(view, "ordering_fields", self.ordering_fields)
        policies = {}
        if declared and declared != "__all__":
            for entry in declared:
                field, policy = _split_field(entry if isinstance(entry, str) else entry[0])
                if policy:
                    policies[field] = policy

        return queryset.order_by(*(_ordering_term(term, policies) for term in ordering))
