from typing import TYPE_CHECKING, Any

from .error_response import (
    AValidateDjango4xxResponseMixin,
    assert_django_4xx_response,
    avalidate_django_4xx_response_decorator,
)
from .mixins import (
    ACreateWithRetrieveModelMixin,
    ActionSerializerMixin,
    ADeleteProtectedModelMixin,
    AGetViewQuerysetMixin,
    AListModelMixin,
    AListWithAdditionalDataMixin,
    APaginateQuerysetMixin,
    ASerializeGetParamsViewMixin,
    ASerializeParamsBaseViewMixin,
    ASerializePostParamsViewMixin,
    AUpdateOrCreateWithRetrieveModelMixin,
    AUpdateWithRetrieveModelMixin,
)
from .pagination import ALimitOffsetAllPagination, ALimitOffsetPagination

if TYPE_CHECKING:
    from .viewsets import ABaseModelViewSet

__all__ = [
    "ABaseModelViewSet",
    "ACreateWithRetrieveModelMixin",
    "ADeleteProtectedModelMixin",
    "AGetViewQuerysetMixin",
    "AListModelMixin",
    "AListWithAdditionalDataMixin",
    "ALimitOffsetAllPagination",
    "ALimitOffsetPagination",
    "APaginateQuerysetMixin",
    "ASerializeGetParamsViewMixin",
    "ASerializeParamsBaseViewMixin",
    "ASerializePostParamsViewMixin",
    "AUpdateOrCreateWithRetrieveModelMixin",
    "AUpdateWithRetrieveModelMixin",
    "AValidateDjango4xxResponseMixin",
    "ActionSerializerMixin",
    "assert_django_4xx_response",
    "avalidate_django_4xx_response_decorator",
]


def __getattr__(name: str) -> Any:
    if name == "ABaseModelViewSet":
        from .viewsets import ABaseModelViewSet  # pylint: disable=import-outside-toplevel

        return ABaseModelViewSet
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
