import pytest
from django.db.models import F
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.request import Request

from tests.testapp.models import Item, ProtectedChild
from yandex_drf_mixins.drf import NullsFirstLastOrderingFilter


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ("name",)


class ItemList(ListAPIView):
    queryset = Item.objects.annotate(rank=F("protectedchild__id"))
    serializer_class = ItemSerializer
    filter_backends = [NullsFirstLastOrderingFilter]
    ordering_fields = ("name", "rank[nulls_last]", ("protectedchild__id[nulls_first]", "Child ID"))
    ordering = ("-rank", "name")


@pytest.fixture
def list_names(db, request_factory):
    for name in ("Zulu", "Lime", "Apple", "Fig"):
        item = Item.objects.create(name=name)
        if name in ("Lime", "Fig"):
            ProtectedChild.objects.create(item=item)

    def fetch(parameter=None, **view_options):
        request = request_factory.get("/items/", {} if parameter is None else {"ordering": parameter})
        response = ItemList.as_view(**view_options)(request)
        assert response.status_code == 200
        return [item["name"] for item in response.data]

    return fetch


@pytest.mark.parametrize(
    ("ordering", "expected"),
    [
        ("rank,name", ["Lime", "Fig", "Apple", "Zulu"]),
        ("-rank,-name", ["Fig", "Lime", "Zulu", "Apple"]),
        ("protectedchild__id,name", ["Apple", "Zulu", "Lime", "Fig"]),
        ("-protectedchild__id,name", ["Apple", "Zulu", "Fig", "Lime"]),
        (None, ["Fig", "Lime", "Apple", "Zulu"]),
        ("rank[nulls_first],-name", ["Zulu", "Lime", "Fig", "Apple"]),
    ],
)
def test_list_ordering(list_names, ordering, expected):
    assert list_names(ordering) == expected


def test_server_only_default_accepts_a_suffix_and_an_expression(list_names):
    assert list_names("rank", ordering_fields=("name",), ordering=("-rank[nulls_first]", F("name").asc())) == [
        "Apple",
        "Zulu",
        "Fig",
        "Lime",
    ]


@pytest.mark.parametrize("ordering_fields", [None, "__all__"])
def test_standard_drf_field_selection(list_names, ordering_fields):
    assert list_names("-name", ordering_fields=ordering_fields) == ["Zulu", "Lime", "Fig", "Apple"]


def test_browsable_choices_use_plain_names_and_keep_custom_labels(request_factory):
    assert NullsFirstLastOrderingFilter().get_valid_fields(ItemList.queryset, ItemList()) == [
        ("name", "name"),
        ("rank", "rank"),
        ("protectedchild__id", "Child ID"),
    ]
    view = ItemList(ordering="-rank[nulls_first]")
    context = NullsFirstLastOrderingFilter().get_template_context(
        Request(request_factory.get("/items/")), view.queryset, view
    )
    assert context["current"] == "-rank"
    assert context["current"] in dict(context["options"])
