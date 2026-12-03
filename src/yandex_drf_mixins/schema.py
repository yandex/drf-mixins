from collections.abc import Callable
from typing import Any

from django.utils.translation import pgettext as django_pgettext

DJANGO_ERROR_ITEM_COMPONENT_NAME = "DjangoErrorItem"
DJANGO_4XX_ERROR_COMPONENT_NAME = "Django4xxError"
DJANGO_4XX_ERROR_RESPONSE_COMPONENT_NAME = "Django4xxErrorResponse"


def _error_item_schema(ref: str) -> dict[str, Any]:
    return {
        "oneOf": [
            {"type": "string"},
            {
                "type": "array",
                "items": {"$ref": ref},
            },
            {
                "type": "object",
                "additionalProperties": {"$ref": ref},
            },
        ]
    }


def _error_response_schema(item_ref: str) -> dict[str, Any]:
    return {
        "oneOf": [
            {
                "type": "array",
                "items": {"$ref": item_ref},
            },
            {
                "type": "object",
                "additionalProperties": {"$ref": item_ref},
            },
        ]
    }


_JSON_SCHEMA_ERROR_ITEM_REF = "#/definitions/errorItem"

DJANGO_4XX_ERROR_JSON_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    **_error_response_schema(_JSON_SCHEMA_ERROR_ITEM_REF),
    "definitions": {
        "errorItem": _error_item_schema(_JSON_SCHEMA_ERROR_ITEM_REF),
    },
}

_DJANGO_ERROR_ITEM_COMPONENT_REF = f"#/components/schemas/{DJANGO_ERROR_ITEM_COMPONENT_NAME}"

DJANGO_4XX_ERROR_OPENAPI_SCHEMAS = {
    DJANGO_ERROR_ITEM_COMPONENT_NAME: _error_item_schema(_DJANGO_ERROR_ITEM_COMPONENT_REF),
    DJANGO_4XX_ERROR_COMPONENT_NAME: _error_response_schema(_DJANGO_ERROR_ITEM_COMPONENT_REF),
}

DJANGO_4XX_ERROR_OPENAPI_REF = {"$ref": f"#/components/schemas/{DJANGO_4XX_ERROR_COMPONENT_NAME}"}
DJANGO_4XX_ERROR_OPENAPI_RESPONSE_REF = {"$ref": f"#/components/responses/{DJANGO_4XX_ERROR_RESPONSE_COMPONENT_NAME}"}


def _build_openapi_examples(pgettext: Callable[[str, str], str]) -> dict[str, Any]:
    # Keep the examples independent of translations of the same text in other apps.
    # Literal pgettext calls let Django's message extractor retain the context.
    return {
        "detail": {
            "summary": pgettext("OpenAPI 4xx example", "General request error"),
            "value": {"detail": pgettext("OpenAPI 4xx example", "Authentication credentials were not provided.")},
        },
        "fieldErrors": {
            "summary": pgettext("OpenAPI 4xx example", "Field errors"),
            "value": {
                "name": [pgettext("OpenAPI 4xx example", "This field is required.")],
                "start_date": [pgettext("OpenAPI 4xx example", "Date has wrong format.")],
            },
        },
        "nestedErrors": {
            "summary": pgettext("OpenAPI 4xx example", "Nested object errors"),
            "value": {"author": {"email": [pgettext("OpenAPI 4xx example", "Enter a valid email address.")]}},
        },
        "listErrors": {
            "summary": pgettext("OpenAPI 4xx example", "Object list errors"),
            "value": [
                {"email": [pgettext("OpenAPI 4xx example", "This field is required.")]},
                {},
            ],
        },
    }


DJANGO_4XX_ERROR_OPENAPI_EXAMPLES = _build_openapi_examples(lambda _context, message: message)


def get_django_4xx_error_openapi_examples() -> dict[str, Any]:
    """Return fresh OpenAPI examples translated into the active Django language."""
    return _build_openapi_examples(django_pgettext)


__all__ = [
    "DJANGO_4XX_ERROR_COMPONENT_NAME",
    "DJANGO_4XX_ERROR_JSON_SCHEMA",
    "DJANGO_4XX_ERROR_OPENAPI_EXAMPLES",
    "DJANGO_4XX_ERROR_OPENAPI_REF",
    "DJANGO_4XX_ERROR_OPENAPI_RESPONSE_REF",
    "DJANGO_4XX_ERROR_OPENAPI_SCHEMAS",
    "DJANGO_4XX_ERROR_RESPONSE_COMPONENT_NAME",
    "DJANGO_ERROR_ITEM_COMPONENT_NAME",
    "get_django_4xx_error_openapi_examples",
]
