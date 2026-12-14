import asyncio
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db.models import ProtectedError, RestrictedError
from django.test import SimpleTestCase
from django.utils.functional import Promise
from django.utils.translation import gettext, override
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail, ValidationError
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory

pytest.importorskip("adrf")

from adrf.generics import GenericAPIView  # noqa: E402

from yandex_drf_mixins.adrf import (  # noqa: E402
    ABaseModelViewSet,
    ACreateWithRetrieveModelMixin,
    ADeleteProtectedModelMixin,
    AGetViewQuerysetMixin,
    ALimitOffsetAllPagination,
    AListModelMixin,
    APaginateQuerysetMixin,
    ASerializeGetParamsViewMixin,
    ASerializeParamsBaseViewMixin,
    AUpdateWithRetrieveModelMixin,
    AValidateDjango4xxResponseMixin,
    avalidate_django_4xx_response_decorator,
)
from yandex_drf_mixins.base.exceptions import RestrictedValidationError  # noqa: E402
from yandex_drf_mixins.base.permissions import acheck_object_permissions  # noqa: E402


class ComposedAsyncView(AGetViewQuerysetMixin, APaginateQuerysetMixin, GenericAPIView):
    pass


@pytest.fixture(params=[ComposedAsyncView, ABaseModelViewSet], ids=["standalone", "base-viewset"])
def async_view(request):
    view = request.param()
    view.request = Request(APIRequestFactory().get("/?limit=1&all=true"))
    return view


@pytest.mark.asyncio
@pytest.mark.parametrize("async_getter", [False, True], ids=["sync", "async"])
async def test_aget_view_queryset_supports_sync_and_async_getters(async_view, async_getter):
    queryset = get_user_model().objects.all()

    def get_queryset():
        return queryset

    async def get_queryset_async():
        return queryset

    async_view.get_queryset = get_queryset_async if async_getter else get_queryset

    assert await async_view.aget_view_queryset() is queryset


class LegacyAsyncLimitOffsetPagination(LimitOffsetPagination):
    async def paginate_queryset(self, queryset, request, view=None):
        return super().paginate_queryset(queryset, request, view=view)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("pagination_class", "expected"),
    [
        (ALimitOffsetAllPagination, [1, 2]),
        (LimitOffsetPagination, [1]),
        (LegacyAsyncLimitOffsetPagination, [1]),
        (None, None),
    ],
)
async def test_apaginate_queryset_supports_adrf_paginator_styles(async_view, pagination_class, expected):
    async_view.pagination_class = pagination_class

    assert await async_view.apaginate_queryset([1, 2]) == expected


class AsyncSaveSerializer:
    def __init__(self):
        self.instance = None

    async def asave(self):
        self.instance = object()
        return self.instance


class AsyncHooksContractTests(SimpleTestCase):
    async def test_default_aperform_create_saves_serializer(self):
        serializer = AsyncSaveSerializer()

        await ACreateWithRetrieveModelMixin().aperform_create(serializer)

        self.assertIsNotNone(serializer.instance)

    async def test_create_contract_rejects_override_without_instance(self):
        class BrokenView(ACreateWithRetrieveModelMixin):
            async def aperform_create(self, serializer):
                return None

            def get_serializer(self, *args, **kwargs):
                class Serializer:
                    instance = None

                    def is_valid(self, *, raise_exception):
                        return True

                return Serializer()

        with self.assertRaises(ImproperlyConfigured):
            await BrokenView().acreate_with_retrieve(type("Request", (), {"data": {}})())

    async def test_default_aperform_update_saves_serializer(self):
        serializer = AsyncSaveSerializer()

        result = await AUpdateWithRetrieveModelMixin().aperform_update(serializer)

        self.assertIsNone(result)
        self.assertIsNotNone(serializer.instance)


class AsyncDeleteContractTests(SimpleTestCase):
    async def test_restricted_error_is_converted_to_scalar_validation_error(self):
        restricted = type(
            "Restricted",
            (),
            {"_meta": type("Meta", (), {"verbose_name": "child"})()},
        )()

        class Instance:
            async def adelete(self):
                raise RestrictedError("restricted", {restricted})

        with self.assertRaises(ValidationError) as raised:
            await ADeleteProtectedModelMixin().aperform_destroy(Instance())

        self.assertEqual(raised.exception.status_code, 400)
        self.assertIsInstance(raised.exception.detail, ErrorDetail)
        self.assertEqual(raised.exception.detail.code, "restricted")
        self.assertIsInstance(raised.exception, RestrictedValidationError)

    def test_default_protected_messages_are_lazy_translations(self):
        self.assertIsInstance(ADeleteProtectedModelMixin.protected_error_message, Promise)
        self.assertIsInstance(ADeleteProtectedModelMixin.protected_object_default_name, Promise)

    async def test_default_aperform_destroy_uses_native_adelete(self):
        class Instance:
            deleted = False

            async def adelete(self):
                self.deleted = True

        instance = Instance()

        await ADeleteProtectedModelMixin().aperform_destroy(instance)

        self.assertTrue(instance.deleted)

    async def test_protected_error_is_converted_to_scalar_validation_error(self):
        protected = type(
            "Protected",
            (),
            {"_meta": type("Meta", (), {"verbose_name": "child"})()},
        )()

        class Instance:
            async def adelete(self):
                raise ProtectedError("protected", {protected})

        with self.assertRaises(ValidationError) as raised:
            await ADeleteProtectedModelMixin().aperform_destroy(Instance())

        self.assertIsInstance(raised.exception.detail, ErrorDetail)
        self.assertEqual(raised.exception.detail.code, "protected")

    async def test_protected_objects_limit_is_configurable(self):
        def protected(name):
            return type(
                "Protected",
                (),
                {"_meta": type("Meta", (), {"verbose_name": name})()},
            )()

        class Instance:
            async def adelete(self):
                raise ProtectedError("protected", [protected("first"), protected("second")])

        class View(ADeleteProtectedModelMixin):
            protected_objects_limit = None

        with self.assertRaises(ValidationError) as raised:
            await View().aperform_destroy(Instance())

        self.assertIn("first, second", str(raised.exception.detail))

    async def test_empty_protected_objects_uses_customizable_default_name(self):
        class Instance:
            async def adelete(self):
                raise ProtectedError("protected", set())

        class View(ADeleteProtectedModelMixin):
            protected_object_default_name = "related records"

        with self.assertRaises(ValidationError) as raised:
            await View().aperform_destroy(Instance())

        self.assertIn("related records", str(raised.exception.detail))

    async def test_protected_error_uses_package_translation(self):
        class Instance:
            async def adelete(self):
                raise ProtectedError("protected", set())

        with override("ru"):
            with self.assertRaises(ValidationError) as raised:
                await ADeleteProtectedModelMixin().aperform_destroy(Instance())

            self.assertEqual(
                str(raised.exception.detail),
                gettext("cannot be deleted because related %(object_name)s exist")
                % {"object_name": gettext("related data")},
            )


class ParamsSerializer(serializers.Serializer):
    value = serializers.IntegerField()


class AsyncParamsContractTests(SimpleTestCase):
    async def test_base_mixin_exposes_validated_params_serializer(self):
        class View(ASerializeParamsBaseViewMixin):
            params_serializer_class = ParamsSerializer

            @property
            def params(self):
                return {"value": 42}

        view = View()
        serializer = await view.aparams_serializer()

        self.assertEqual(serializer.validated_data, {"value": 42})
        self.assertIs(serializer, await view.aparams_serializer())
        self.assertEqual(await view.avalidated_params(), {"value": 42})

    async def test_avalidated_params_returns_validated_data(self):
        class View(ASerializeGetParamsViewMixin):
            params_serializer_class = ParamsSerializer

        view = View()
        view.request = Request(APIRequestFactory().get("/?value=11"))

        self.assertEqual(await view.avalidated_params(), {"value": 11})


class AsyncErrorResponseContractTests(SimpleTestCase):
    async def test_async_decorator_validates_response(self):
        response = Response({"detail": "Not found."}, status=404)

        class Client(AValidateDjango4xxResponseMixin):
            @avalidate_django_4xx_response_decorator
            async def request(self):
                return response

        self.assertIs(await Client().request(), response)

    async def test_async_decorator_rejects_invalid_response(self):
        class Client(AValidateDjango4xxResponseMixin):
            @avalidate_django_4xx_response_decorator
            async def request(self):
                return Response(None, status=400)

        with self.assertRaises(AssertionError):
            await Client().request()

    @patch("yandex_drf_mixins.base.error_response.logger")
    async def test_async_decorator_logs_invalid_response_in_soft_mode(self, logger):
        class Client(AValidateDjango4xxResponseMixin):
            raise_django_4xx_response_validation_error = False

            @avalidate_django_4xx_response_decorator
            async def request(self):
                return Response(None, status=400)

        response = await Client().request()

        self.assertEqual(response.status_code, 400)
        logger.error.assert_called_once()
        self.assertEqual(logger.error.call_args.args[0], "%s")
        self.assertEqual(logger.error.call_args.kwargs, {"exc_info": True})

    def test_adrf_mixin_validates_finalized_response(self):
        class BaseView:
            def finalize_response(self, request, response, *args, **kwargs):
                return response

        class View(AValidateDjango4xxResponseMixin, BaseView):
            pass

        with self.assertRaises(AssertionError):
            View().finalize_response(None, Response(None, status=400))


class AsyncQuerysetContractTests(SimpleTestCase):
    async def test_alist_supports_async_get_queryset_and_sync_filter(self):
        calls = []

        class Serializer:
            adata = asyncio.sleep(0, result=[{"id": 1}])

        class View(AGetViewQuerysetMixin, AListModelMixin):
            async def get_queryset(self):
                calls.append("get")
                return [1]

            def filter_queryset(self, queryset):
                calls.append("filter")
                return queryset

            async def apaginate_queryset(self, queryset):
                return None

            def get_serializer(self, *args, **kwargs):
                return Serializer()

        response = await View().alist()

        self.assertEqual(response.data, [{"id": 1}])
        self.assertEqual(calls, ["get", "filter"])

    async def test_aget_view_queryset_is_a_required_mixin_method(self):
        with self.assertRaises(NotImplementedError):
            await AListModelMixin().aget_view_queryset()

        class View(AListModelMixin):
            async def aget_view_queryset(self):
                return [1]

        self.assertEqual(await View().aget_view_queryset(), [1])


class AsyncPermissionsContractTests(SimpleTestCase):
    async def test_preserves_permission_order_and_stops_after_first_denial(self):
        calls = []

        class AllowedSyncPermission:
            def has_object_permission(self, request, view, obj):
                calls.append("allowed-sync")
                return True

        class DeniedPermission:
            message = "denied"
            code = "denied"

            async def has_object_permission(self, request, view, obj):
                calls.append("denied-async")
                return False

        class UnreachedSyncPermission:
            def has_object_permission(self, request, view, obj):
                calls.append("unreached-sync")
                return True

        class View:
            def permission_denied(self, request, message, code):
                raise PermissionError(message, code)

        with self.assertRaises(PermissionError):
            await acheck_object_permissions(
                View(),
                object(),
                object(),
                [AllowedSyncPermission(), DeniedPermission(), UnreachedSyncPermission()],
            )

        self.assertEqual(calls, ["allowed-sync", "denied-async"])


class AsyncPaginationContractTests(SimpleTestCase):
    async def test_all_returns_a_lazy_slice_after_async_count(self):
        class AsyncQueryset:
            def __init__(self, values):
                self.values = values

            async def acount(self):
                return len(self.values)

            def __getitem__(self, item):
                return self.values[item]

        request = Request(APIRequestFactory().get("/?all=true"))

        result = await ALimitOffsetAllPagination().apaginate_queryset(AsyncQueryset([1, 2]), request)

        self.assertEqual(result, [1, 2])
