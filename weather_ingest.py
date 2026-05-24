import requests
import json

def fetch_weather():
    latitude = 32.8998
    longitude = -97.0403

    points_url = f"https://api.weather.gov/points/{latitude},{longitude}"

    headers = {
        "User-Agent": "dfw-airport-ops-project"
    }

    points_response = requests.get(points_url, headers=headers)
    points_data = points_response.json()

    hourly_forecast_url = points_data["properties"]["forecastHourly"]

    forecast_response = requests.get(hourly_forecast_url, headers=headers)
    forecast_data = forecast_response.json()

    with open("dfw_weather_raw.json", "w", encoding="utf-8") as file:
        json.dump(forecast_data, file, indent=4)

    print("Raw weather data saved to dfw_weather_raw.json")
