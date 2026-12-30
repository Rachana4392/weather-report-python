"""weather.py: today's weather for any city, from the free Open-Meteo service. It needs no API key.

    python weather.py Pune
    python weather.py "Leh, India"               a country or state after a comma narrows the search
    python weather.py                            asks for the city
    python weather.py Pune --saved data/saved    the saved answers in data/saved instead of the internet

Done for you: the addresses and settings, Place, the weather-code names and main().
Yours: TODO 1 to TODO 5. Run "python check.py" after each one.

Every function that talks to the internet takes get=requests.get. The program uses the real requests.get;
check.py and --saved pass a stand-in that answers from saved files, so they work without the internet.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date

import requests

from offline import saved_answers

GEOCODING_URL = 'https://geocoding-api.open-meteo.com/v1/search'
FORECAST_URL = 'https://api.open-meteo.com/v1/forecast'
TIMEOUT = 10            # seconds to wait for an answer before giving up
CURRENT = ['temperature_2m', 'relative_humidity_2m', 'wind_speed_10m', 'weather_code']
DAILY = ['temperature_2m_max', 'temperature_2m_min', 'precipitation_probability_max', 'wind_speed_10m_max',
         'weather_code']

# WMO weather codes, as Open-Meteo's documentation lists them.
WEATHER_CODES = {
    0: 'clear sky', 1: 'mainly clear', 2: 'partly cloudy', 3: 'overcast', 45: 'fog', 48: 'depositing rime fog',
    51: 'light drizzle', 53: 'moderate drizzle', 55: 'dense drizzle', 56: 'light freezing drizzle',
    57: 'dense freezing drizzle', 61: 'slight rain', 63: 'moderate rain', 65: 'heavy rain',
    66: 'light freezing rain', 67: 'heavy freezing rain', 71: 'slight snowfall', 73: 'moderate snowfall',
    75: 'heavy snowfall', 77: 'snow grains', 80: 'slight rain showers', 81: 'moderate rain showers',
    82: 'violent rain showers', 85: 'slight snow showers', 86: 'heavy snow showers', 95: 'thunderstorm',
    96: 'thunderstorm with slight hail', 97: 'heavy thunderstorm', 99: 'thunderstorm with heavy hail',
}


class WeatherError(Exception):
    """A problem to tell the user in plain words, instead of a Traceback."""


@dataclass
class Place:
    name: str
    region: str             # the state or province (admin1); '' when the service gives none
    country: str
    latitude: float
    longitude: float

    def label(self) -> str:
        """'Pune, Maharashtra, India', leaving out any part that is empty."""
        return ', '.join(part for part in (self.name, self.region, self.country) if part)


def describe(code) -> str:
    """A weather code in words: 0 -> 'clear sky'. Done for you."""
    return WEATHER_CODES.get(code, f'weather code {code}')


# ------------------------------------------------------------------------------ TODO 1: one request
def get_json(url: str, params: dict, get=requests.get) -> dict:
    """Ask the service for JSON and turn network/service errors into readable WeatherError messages."""
    try:
        response = get(url, params=params, timeout=TIMEOUT)
    except (requests.exceptions.Timeout,):
        raise WeatherError(f'The weather service did not answer within {TIMEOUT} seconds. Please try again.') from None
    except requests.exceptions.ConnectionError:
        raise WeatherError('Could not reach the weather service. Check your internet connection and try again.') from None
    except requests.exceptions.RequestException as err:
        raise WeatherError(f'Could not contact the weather service: {err}') from None

    status = getattr(response, 'status_code', 200)
    if status != 200:
        try:
            body = response.json()
        except (ValueError, requests.exceptions.RequestException):
            body = {}
        reason = body.get('reason') if isinstance(body, dict) else None
        if reason:
            raise WeatherError(str(reason))
        raise WeatherError(f'The weather service returned status {status}.')

    try:
        data = response.json()
    except (ValueError, requests.exceptions.RequestException):
        raise WeatherError('The weather service sent an answer that is not JSON.') from None
    if not isinstance(data, dict):
        raise WeatherError('The weather service sent an answer that is not JSON.')
    return data


# ------------------------------------------------------------------------------ TODO 2: where is it?
def find_place(name: str, get=requests.get) -> Place:
    """Look up a city and return the first match."""
    name = str(name).strip()
    if not name:
        raise WeatherError('Please type a city name.')
    data = get_json(GEOCODING_URL, {
        'name': name, 'count': 1, 'language': 'en', 'format': 'json'
    }, get)
    results = data.get('results') or []
    if not results:
        raise WeatherError(
            f"No place called '{name}' was found. Check the spelling, or add the country: Pune, India."
        )
    item = results[0]
    return Place(
        str(item.get('name') or name),
        str(item.get('admin1') or ''),
        str(item.get('country') or ''),
        float(item['latitude']),
        float(item['longitude'])
    )


# ------------------------------------------------------------------------------ TODO 3: the forecast
def get_forecast(place: Place, get=requests.get) -> dict:
    """Fetch current conditions and today's daily forecast."""
    params = {
        'latitude': place.latitude,
        'longitude': place.longitude,
        'current': ','.join(CURRENT),
        'daily': ','.join(DAILY),
        'timezone': 'auto',
        'forecast_days': 1
    }
    data = get_json(FORECAST_URL, params, get)
    if not isinstance(data.get('current'), dict) or not isinstance(data.get('daily'), dict):
        raise WeatherError('The weather service did not return a complete forecast.')
    return data


# ------------------------------------------------------------------------------ TODO 4: the report
def make_report(place: Place, data: dict) -> str:
    """Format current conditions and today's forecast using units supplied by the API."""
    current = data.get('current') or {}
    daily = data.get('daily') or {}
    current_units = data.get('current_units') or {}
    daily_units = data.get('daily_units') or {}

    def first(block: dict, key: str):
        raw = block.get(key)
        if isinstance(raw, list):
            return raw[0] if raw else None
        return raw

    def value(block: dict, units: dict, key: str) -> str:
        val = first(block, key)
        if val is None:
            return 'not available'
        unit = units.get(key, '')
        if not unit:
            return str(val)
        return f'{val}%' if unit == '%' else f'{val} {unit}'

    now_raw = str(current.get('time') or '')
    now_label = f'Now, {now_raw[11:16]}' if len(now_raw) >= 16 else 'Now'
    now_code = current.get('weather_code')
    now_desc = describe(now_code) if now_code is not None else 'not available'

    day_times = daily.get('time')
    day_label = 'Today'
    if isinstance(day_times, list) and day_times and isinstance(day_times[0], str):
        try:
            today = date.fromisoformat(day_times[0])
            day_label = f'Today, {today.day} {today:%b}'
        except ValueError:
            pass
    day_code = first(daily, 'weather_code')
    day_desc = describe(day_code) if day_code is not None else 'not available'

    rows = [
        (now_label, f"{value(current, current_units, 'temperature_2m')}, {now_desc}"),
        ('Humidity', value(current, current_units, 'relative_humidity_2m')),
        ('Wind now', value(current, current_units, 'wind_speed_10m')),
        (day_label, f"{value(daily, daily_units, 'temperature_2m_min')} to {value(daily, daily_units, 'temperature_2m_max')}, {day_desc}"),
        ('Chance of rain', value(daily, daily_units, 'precipitation_probability_max')),
        ('Wind up to', value(daily, daily_units, 'wind_speed_10m_max')),
    ]
    lines = [f'Weather for {place.label()}']
    lines.extend(f'  {label:<16}{text}' for label, text in rows)
    lines.append('Weather data by Open-Meteo.com')
    return '\n'.join(lines)


# ------------------------------------------------------------------------------ TODO 5: all together
def weather_for(name: str, get=requests.get) -> str:
    """Find a place, fetch its forecast and return a readable report."""
    place = find_place(name, get)
    data = get_forecast(place, get)
    return make_report(place, data)

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Today's weather for a city, from Open-Meteo.")
    parser.add_argument('city', nargs='*', help='the city, such as Pune or "Leh, India"')
    parser.add_argument('--saved', metavar='FOLDER', help='answer from saved files instead of the internet')
    args = parser.parse_args(argv)
    try:
        name = ' '.join(args.city) or input('City: ')
        get = saved_answers(args.saved) if args.saved else requests.get
        print(weather_for(name, get))
    except WeatherError as err:
        print(f'Sorry: {err}')
        return 1
    except (EOFError, KeyboardInterrupt):
        print()
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
