"""Tests for municipality resolution from geographic coordinates."""

import pytest

from src.municipality_resolver import MunicipalityResolver


@pytest.fixture(scope="module")
def resolver():
    return MunicipalityResolver()


@pytest.mark.parametrize(
    "latitude, longitude, expected_code, expected_name",
    [
        (46.5547, 15.6459, "070", "Maribor"),
        (46.0569, 14.5058, "061", "Ljubljana"),
        (46.3683, 14.1146, "003", "Bled"),
    ]
)
def test_resolve_slovenian_municipality(
    resolver, latitude, longitude, expected_code, expected_name
):
    result = resolver.resolve(latitude, longitude)

    assert result is not None
    assert result["code"] == expected_code
    assert result["name"] == expected_name


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (47.0707, 15.4395),  # Graz
        (45.8150, 15.9819),  # Zagreb
        (48.2082, 16.3738),  # Vienna
    ]
)
def test_resolve_location_outside_slovenia(
    resolver, latitude, longitude
):
    assert resolver.resolve(latitude, longitude) is None


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (91, 15),
        (-91, 15),
        (46, 181),
        (46, -181),
    ]
)
def test_invalid_coordinates(resolver, latitude, longitude):
    with pytest.raises(ValueError):
        resolver.resolve(latitude, longitude)


def test_all_municipalities_loaded(resolver):
    assert len(resolver.municipalities) == 212


def test_municipality_codes_are_unique(resolver):
    codes = [
        municipality["code"]
        for municipality in resolver.municipalities
    ]

    assert len(codes) == len(set(codes))