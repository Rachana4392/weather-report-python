# Weather Report from a Public API

A Python command-line application that fetches current weather conditions and today's forecast for any city using the public [Open-Meteo](https://open-meteo.com/) Geocoding and Forecast APIs. It is designed to handle invalid city names, network failures, timeouts, and malformed responses gracefully with plain-language error messages instead of crashing.

Weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0). No API key is required.

## Features

- Look up any city by name, or narrow ambiguous names with a country or state after a comma (for example, `"Leh, India"`).
- Interactive prompt if no city argument is passed on the command line.
- Displays current time, temperature, weather condition (mapped from WMO weather codes), relative humidity, and current wind speed.
- Displays today's date, minimum and maximum temperatures, daily weather outlook, chance of rain, and maximum wind speed.
- Uses measurement units directly from the API response (`current_units` and `daily_units`) and handles missing values (`null`) cleanly.
- Handles empty input, unknown cities, request timeouts (10 seconds), internet connection errors, HTTP error responses, and invalid JSON without tracebacks.
- Supports offline testing using saved API-shaped responses via `--saved data/saved`.

## Project Structure

- `weather.py` — main CLI program, API requests, report formatting, and error handling.
- `offline.py` — loads saved geocoding and forecast JSON files for offline testing.
- `check.py` — supplied automated verification suite (15 checks).
- `requirements.txt` — Python package dependencies (`requests`).
- `data/saved/geocoding.json` — sample geocoding responses for offline testing.
- `data/saved/forecast.json` — sample forecast responses for offline testing.
- `screenshot.png` — terminal screenshot showing live and saved weather reports.
- `screenshot-checks.png` — terminal screenshot showing error handling and all 15 passing checks.

## Python Requirements

- Python **3.10** or newer
- `requests` (listed in `requirements.txt`)

## Installation

1. Clone the repository and open the project folder:

```bash
git clone https://github.com/venu4340/weather-report-python.git
cd weather-report-python
```

2. (Optional) Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## How to Run

Fetch live weather for a city:

```bash
python weather.py Pune
```

Narrow a search by adding a country or state after a comma:

```bash
python weather.py "Leh, India"
```

Run without arguments to enter the city interactively:

```bash
python weather.py
```

Run in offline mode using the saved sample responses (no internet required):

```bash
python weather.py Pune --saved data/saved
python weather.py "Leh, India" --saved data/saved
```

## API Information

This application uses two free, unauthenticated Open-Meteo endpoints:

1. **Open-Meteo Geocoding API** (`https://geocoding-api.open-meteo.com/v1/search`)
   - Query parameters: `name`, `count=1`, `language=en`, `format=json`
   - Returns matching place metadata including `name`, `admin1` (state/region), `country`, `latitude`, and `longitude`.

2. **Open-Meteo Weather Forecast API** (`https://api.open-meteo.com/v1/forecast`)
   - Query parameters: `latitude`, `longitude`, `current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code`, `daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,weather_code`, `timezone=auto`, `forecast_days=1`
   - Returns current conditions, today's forecast, and their units (`current_units`, `daily_units`).

No API key, token, or secret is required. Data is provided by [Open-Meteo.com](https://open-meteo.com/) under the [CC BY 4.0](https://open-meteo.com/en/licence) licence.

## Sample Terminal Output

### Live API Output

```text
> python weather.py Pune
Weather for Pune, Maharashtra, India
  Now, 15:45      30.7 °C, clear sky
  Humidity        35%
  Wind now        3.6 km/h
  Today, 29 Dec   18.9 °C to 30.8 °C, light drizzle
  Chance of rain  10%
  Wind up to      6.4 km/h
Weather data by Open-Meteo.com
```

### Offline Saved Output

```text
> python weather.py "Leh, India" --saved data/saved
Weather for Leh, Ladakh, India
  Now, 09:30      -6.4 °C, slight snowfall
  Humidity        35%
  Wind now        12.6 km/h
  Today, 8 Dec    -11.3 °C to 1.8 °C, moderate snowfall
  Chance of rain  not available
  Wind up to      24.1 km/h
Weather data by Open-Meteo.com
```

## Error Handling

All API requests pass through `get_json()` with a 10-second `TIMEOUT` and convert failures into `WeatherError` messages handled cleanly in `main()` (exiting with status code `1` and printing `Sorry: ...` without a traceback):

| Scenario | How it is handled | Message shown to user |
| --- | --- | --- |
| Empty city input | Validated before making any API request | `Sorry: Please type a city name.` |
| Unknown / misspelled city | Handles missing or empty `results` list in geocoding JSON | `Sorry: No place called 'Pnue' was found. Check the spelling, or add the country: Pune, India.` |
| Slow API / timeout | Catches `requests.exceptions.Timeout` (including `ConnectTimeout`) before `ConnectionError` | `Sorry: The weather service did not answer within 10 seconds. Please try again.` |
| No internet / DNS failure | Catches `requests.exceptions.ConnectionError` | `Sorry: Could not reach the weather service. Check your internet connection and try again.` |
| HTTP 4xx / 5xx error | Reads Open-Meteo's JSON `reason` when present; otherwise reports HTTP status code | Service reason or `Sorry: The weather service returned status 503.` |
| Non-JSON or incomplete forecast | Catches `ValueError` on `.json()` and checks `current`/`daily` blocks | `Sorry: The weather service sent an answer that is not JSON.` / `Sorry: The weather service did not return a complete forecast.` |

## Application Screenshots

### Live & Saved Weather Reports

![Live and Saved Weather Report Output](screenshot.png)

### Error Handling & Automated Checks

![Error Handling and Automated Checks](screenshot-checks.png)

## How to Run the Tests

Run the supplied 15-check verification script:

```bash
python check.py
```

`check.py` runs completely offline using `offline.py` and mock responses in `data/saved/` to verify timeout handling, connection errors, HTTP error reporting, geocoding parameters, forecast parameters, report formatting, unit handling, missing values, and secret-free code.

You can also verify offline CLI behavior directly:

```bash
python weather.py Pune --saved data/saved
python weather.py Leh --saved data/saved
python weather.py "Leh, India" --saved data/saved
python weather.py Pnue --saved data/saved
```
