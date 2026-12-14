"""Cuaca + advisory (FASE 3).

Provider dipilih di **Agriculture Settings** (`weather_provider`). Endpoint ini
mem-proxy provider dari server supaya **API key tidak pernah masuk ke APK**, dan
meng-cache hasilnya per koordinat.

Provider:
- ``Open-Meteo``  : gratis, tanpa API key (default).
- ``OpenWeather`` : butuh ``weather_api_key`` (disimpan di server).
- ``Nonaktif``    : mematikan fitur.

Catatan: BMKG belum menyediakan API lat/lon publik yang stabil, jadi Open-Meteo
dipakai sebagai default gratis; OpenWeather tersedia bila butuh data lain.
"""

import frappe
import requests
from frappe.utils import cint, flt

REQUEST_TIMEOUT = 10
DEFAULT_TTL_SECONDS = 3600


@frappe.whitelist()
def get_weather(lat=None, lon=None):
    """Cuaca ringkas + advisory untuk satu titik. Aman dipanggil dari mobile."""
    settings = frappe.get_single("Agriculture Settings")
    provider = (settings.get("weather_provider") or "Open-Meteo").strip()
    if provider == "Nonaktif":
        return {"available": False, "reason": "disabled"}

    latitude = flt(lat) if lat is not None else flt(settings.get("weather_lat"))
    longitude = flt(lon) if lon is not None else flt(settings.get("weather_lon"))
    if not _known_coordinate(longitude, latitude):
        return {"available": False, "reason": "location_missing"}

    cache_key = f"field_api:weather:{provider}:{round(latitude, 2)}:{round(longitude, 2)}"
    cached = frappe.cache.get_value(cache_key)
    if cached:
        return cached

    try:
        if provider == "OpenWeather":
            raw = _openweather(latitude, longitude, settings)
        else:
            raw = _open_meteo(latitude, longitude)
    except Exception:
        frappe.log_error(frappe.get_traceback(), "field_api weather provider error")
        return {"available": False, "reason": "provider_error"}
    if not raw:
        return {"available": False, "reason": "provider_unavailable"}

    result = normalise(provider, raw)
    ttl = cint(settings.get("weather_cache_minutes") or 60) * 60 or DEFAULT_TTL_SECONDS
    frappe.cache.set_value(cache_key, result, expires_in_sec=ttl)
    return result


def _known_coordinate(longitude, latitude):
    return not (abs(flt(longitude)) < 1e-9 and abs(flt(latitude)) < 1e-9)


def _open_meteo(latitude, longitude):
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,precipitation,weather_code",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
            "timezone": "auto",
            "forecast_days": 3,
        },
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def _openweather(latitude, longitude, settings):
    api_key = None
    try:
        api_key = settings.get_password("weather_api_key")
    except Exception:
        api_key = None
    if not api_key:
        return None
    response = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
            "units": "metric",
        },
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def normalise(provider, raw):
    """Provider JSON -> shape stabil yang dipakai aplikasi."""
    if provider == "OpenWeather":
        main = raw.get("main") or {}
        weather = (raw.get("weather") or [{}])[0]
        rain = (raw.get("rain") or {}).get("1h") or 0
        return {
            "available": True,
            "provider": provider,
            "current": {
                "temperature_c": main.get("temp"),
                "precipitation_mm": rain,
                "code": weather.get("id"),
                "label": weather.get("description") or "",
            },
            "daily": [],
            "advisory": build_advisory([], rain),
        }

    current = raw.get("current") or {}
    daily = raw.get("daily") or {}
    times = daily.get("time") or []
    days = []
    for index, date in enumerate(times[:3]):
        days.append(
            {
                "date": date,
                "temp_max_c": _at(daily.get("temperature_2m_max"), index),
                "temp_min_c": _at(daily.get("temperature_2m_min"), index),
                "rain_probability": _at(daily.get("precipitation_probability_max"), index),
                "code": _at(daily.get("weather_code"), index),
            }
        )
    rain = current.get("precipitation")
    return {
        "available": True,
        "provider": provider,
        "current": {
            "temperature_c": current.get("temperature_2m"),
            "precipitation_mm": rain,
            "code": current.get("weather_code"),
            "label": "",
        },
        "daily": days,
        "advisory": build_advisory(days, rain),
    }


def build_advisory(days, current_rain):
    """Aturan advisory sederhana, dalam Bahasa Indonesia."""
    advice = []
    rain_probability = max([flt(day.get("rain_probability")) for day in days] or [0])
    temp_max = max([flt(day.get("temp_max_c")) for day in days] or [0])

    if flt(current_rain) > 0 or rain_probability >= 60:
        advice.append(
            {
                "code": "delay_spray",
                "label": "Hujan berpotensi — tunda penyemprotan/pemupukan.",
            }
        )
    if temp_max >= 34:
        advice.append(
            {
                "code": "irrigate",
                "label": "Suhu tinggi — pertimbangkan irigasi tambahan.",
            }
        )
    if rain_probability < 20 and temp_max and temp_max < 34:
        advice.append(
            {"code": "good_window", "label": "Cuaca relatif baik untuk kegiatan lapangan."}
        )
    return advice


def _at(values, index):
    try:
        return values[index]
    except (TypeError, IndexError, KeyError):
        return None