"""Resolve Slovenian municipalities from geographic coordinates."""

import json
from pathlib import Path

from shapely.geometry import Point, shape


DEFAULT_GEOJSON_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "OB.geojson"
)


class MunicipalityResolver:
    """Find a municipality using its geographic boundaries."""

    def __init__(self, geojson_path=DEFAULT_GEOJSON_PATH):
        self.municipalities = self._load_municipalities(geojson_path)

    def _load_municipalities(self, geojson_path):
        """Load municipality codes, names and geometries."""

        with open(geojson_path, encoding="utf-8") as file:
            data = json.load(file)

        municipalities = []

        for feature in data["features"]:
            properties = feature["properties"]

            municipalities.append({
                "code": str(properties["OB_ID"]).zfill(3),
                "name": properties["OB_UIME"],
                "geometry": shape(feature["geometry"])
            })

        return sorted(
            municipalities,
            key=lambda municipality: municipality["code"]
        )

    def resolve(self, latitude: float, longitude: float) -> dict | None:
        """Return the municipality containing the given location."""

        if not -90 <= latitude <= 90:
            raise ValueError("Invalid latitude.")

        if not -180 <= longitude <= 180:
            raise ValueError("Invalid longitude.")

        point = Point(longitude, latitude)

        for municipality in self.municipalities:
            if municipality["geometry"].covers(point):
                return {
                    "code": municipality["code"],
                    "name": municipality["name"]
                }

        return None