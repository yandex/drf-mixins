from collections.abc import Callable
from typing import Any

from django.utils.translation import gettext as django_gettext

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


def _build_openapi_examples(gettext: Callable[[str], str]) -> dict[str, Any]:
    # Keep gettext calls visible to Django's message extractor.
    return {
        "detail": {
            "summary": gettext("General request error"),
            "value": {"detail": gettext("Authentication credentials were not provided.")},
        },
        "fieldErrors": {
            "summary": gettext("Field errors"),
            "value": {
                "name": [gettext("This field is required.")],
                "start_date": [gettext("Date has wrong format.")],
            },
        },
        "nestedErrors": {
            "summary": gettext("Nested object errors"),
            "value": {"author": {"email": [gettext("Enter a valid email address.")]}},
        },
        "listErrors": {
            "summary": gettext("Object list errors"),
            "value": [
                {"email": [gettext("This field is required.")]},
                {},
            ],
        },
    }


DJANGO_4XX_ERROR_OPENAPI_EXAMPLES = _build_openapi_examples(lambda message: message)


def get_django_4xx_error_openapi_examples() -> dict[str, Any]:
    """Return fresh OpenAPI examples translated into the active Django language."""
    return _build_openapi_examples(django_gettext)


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
