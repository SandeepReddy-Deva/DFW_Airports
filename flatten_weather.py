import json
import csv
from datetime import datetime

def flatten_weather():
    with open("dfw_weather_raw.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    periods = data.get("properties", {}).get("periods", [])
    ingestion_time = datetime.now().isoformat()

    with open("dfw_weather_flat.csv", "w", newline="", encoding="utf-8") as outfile:
        writer = csv.writer(outfile)

        writer.writerow([
            "forecast_time",
            "temperature",
            "temperature_unit",
            "wind_speed",
            "wind_direction",
            "short_forecast",
            "precipitation_probability",
            "is_daytime",
            "ingestion_time"
        ])

        for period in periods:
            writer.writerow([
                period.get("startTime") or "Unknown",
                period.get("temperature"),
                period.get("temperatureUnit") or "Unknown",
                period.get("windSpeed") or "Unknown",
                period.get("windDirection") or "Unknown",
                period.get("shortForecast") or "Unknown",
                period.get("probabilityOfPrecipitation", {}).get("value"),
                period.get("isDaytime"),
                ingestion_time
            ])

    print("Flat weather CSV created")
