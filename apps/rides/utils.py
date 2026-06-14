"""
Distance and fare helpers for ride booking.
"""

import math
from decimal import Decimal

from django.conf import settings


def haversine_km(lat1, lng1, lat2, lng2):
    """
    Haversine formula — great-circle distance between two GPS points in km.
    Accepts float, Decimal, or str coordinates.
    """
    lat1, lng1, lat2, lng2 = map(float, [lat1, lng1, lat2, lng2])
    r = 6371  # Earth radius in km

    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)

    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 2)


def calculate_fare(distance_km):
    """
    fare = base_fare + (distance_km × per_km_rate)
    Uses values from Django settings (.env configurable).
    """
    distance = Decimal(str(distance_km))
    fare = Decimal(settings.BASE_FARE) + distance * Decimal(settings.PER_KM_RATE)
    return fare.quantize(Decimal('0.01'))
