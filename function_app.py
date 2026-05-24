import os
import io
import csv
import json
import re
import logging
from datetime import datetime

import requests
import azure.functions as func
from azure.storage.blob import BlobServiceClient

app = func.FunctionApp()


def upload_text(blob_service_client, container_name, blob_name, content, content_type):
    container_client = blob_service_client.get_container_client(container_name)
    try:
        container_client.create_container()
    except Exception:
        pass

    blob_client = container_client.get_blob_client(blob_name)
    blob_client.upload_blob(content, overwrite=True, content_type=content_type)


def csv_string_from_rows(headers, rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def fetch_flights(api_key):
    base_url = "http://api.aviationstack.com/v1/flights"
    params = {
        "access_key": api_key,
        "arr_iata": "DFW"
    }

    response = requests.get(base_url, params=params, timeout=60)
    response.raise_for_status()
    return response.json()


def fetch_weather():
    latitude = 32.8998
    longitude = -97.0403

    headers = {
        "User-Agent": "dfw-airport-ops-project"
    }

    points_url = f"https://api.weather.gov/points/{latitude},{longitude}"
    points_response = requests.get(points_url, headers=headers, timeout=60)
    points_response.raise_for_status()
    points_data = points_response.json()

    hourly_forecast_url = points_data["properties"]["forecastHourly"]

    forecast_response = requests.get(hourly_forecast_url, headers=headers, timeout=60)
    forecast_response.raise_for_status()
    return forecast_response.json()


def flatten_flights(raw_flights, ingestion_time):
    rows = []
    flights = raw_flights.get("data", [])

    for flight in flights:
        row = {
            "flight_number": flight.get("flight", {}).get("iata") or "Unknown",
            "airline": flight.get("airline", {}).get("name") or "Unknown",
            "flight_status": flight.get("flight_status") or "Unknown",
            "departure_airport": flight.get("departure", {}).get("airport") or "Unknown",
            "arrival_airport": flight.get("arrival", {}).get("airport") or "Unknown",
            "scheduled_departure": flight.get("departure", {}).get("scheduled") or "Unknown",
            "scheduled_arrival": flight.get("arrival", {}).get("scheduled") or "Unknown",
            "ingestion_time": ingestion_time
        }

        if row["flight_number"] == "Unknown" and row["airline"] == "Unknown":
            continue

        rows.append(row)

    return rows


def flatten_weather(raw_weather, ingestion_time):
    rows = []
    periods = raw_weather.get("properties", {}).get("periods", [])

    for period in periods:
        row = {
            "forecast_time": period.get("startTime") or "Unknown",
            "temperature": period.get("temperature"),
            "temperature_unit": period.get("temperatureUnit") or "Unknown",
            "wind_speed": period.get("windSpeed") or "Unknown",
            "wind_direction": period.get("windDirection") or "Unknown",
            "short_forecast": period.get("shortForecast") or "Unknown",
            "precipitation_probability": period.get("probabilityOfPrecipitation", {}).get("value"),
            "is_daytime": period.get("isDaytime"),
            "ingestion_time": ingestion_time
        }
        rows.append(row)

    return rows


def extract_wind_speed(wind_text):
    if not wind_text or wind_text == "Unknown":
        return 0

    numbers = re.findall(r"\d+", str(wind_text))
    if not numbers:
        return 0

    return max(int(num) for num in numbers)


def calculate_weather_risk(precipitation_probability, wind_speed_text):
    try:
        precip = int(precipitation_probability) if precipitation_probability not in ("", None, "Unknown") else 0
    except ValueError:
        precip = 0

    wind_speed = extract_wind_speed(wind_speed_text)

    if precip >= 60 or wind_speed >= 20:
        return "High"
    if precip >= 30 or wind_speed >= 10:
        return "Medium"
    return "Low"


def combine_data(flight_rows, weather_rows):
    weather_lookup = {}

    for row in weather_rows:
        forecast_time = row["forecast_time"]
        if forecast_time == "Unknown":
            continue
        weather_lookup[forecast_time[:13]] = row

    combined_rows = []

    for flight in flight_rows:
        scheduled_arrival = flight["scheduled_arrival"]
        if scheduled_arrival == "Unknown":
            continue

        flight_hour = scheduled_arrival[:13]
        weather_row = weather_lookup.get(flight_hour)
        if not weather_row:
            continue

        combined_rows.append({
            "flight_number": flight["flight_number"],
            "airline": flight["airline"],
            "flight_status": flight["flight_status"],
            "departure_airport": flight["departure_airport"],
            "arrival_airport": flight["arrival_airport"],
            "scheduled_departure": flight["scheduled_departure"],
            "scheduled_arrival": flight["scheduled_arrival"],
            "temperature": weather_row["temperature"],
            "wind_speed": weather_row["wind_speed"],
            "short_forecast": weather_row["short_forecast"],
            "precipitation_probability": weather_row["precipitation_probability"],
            "weather_risk_flag": calculate_weather_risk(
                weather_row["precipitation_probability"],
                weather_row["wind_speed"]
            )
        })

    return combined_rows


@app.timer_trigger(schedule="0 */5 * * * *", arg_name="mytimer", run_on_startup=True)
def airport_pipeline(mytimer: func.TimerRequest) -> None:
    logging.info("Airport pipeline started")

    aviationstack_api_key = os.getenv("AVIATIONSTACK_API_KEY")
    storage_connection_string = os.getenv("AzureWebJobsStorage")
    container_name = os.getenv("DATA_CONTAINER", "airport-ops-data")

    if not aviationstack_api_key:
        raise ValueError("AVIATIONSTACK_API_KEY is not set")

    if not storage_connection_string:
        raise ValueError("AzureWebJobsStorage is not set")

    run_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    ingestion_time = datetime.utcnow().isoformat()

    blob_service_client = BlobServiceClient.from_connection_string(storage_connection_string)

    raw_flights = fetch_flights(aviationstack_api_key)
    raw_weather = fetch_weather()

    flight_rows = flatten_flights(raw_flights, ingestion_time)
    weather_rows = flatten_weather(raw_weather, ingestion_time)
    combined_rows = combine_data(flight_rows, weather_rows)

    flights_headers = [
        "flight_number", "airline", "flight_status", "departure_airport",
        "arrival_airport", "scheduled_departure", "scheduled_arrival", "ingestion_time"
    ]
    weather_headers = [
        "forecast_time", "temperature", "temperature_unit", "wind_speed",
        "wind_direction", "short_forecast", "precipitation_probability",
        "is_daytime", "ingestion_time"
    ]
    combined_headers = [
        "flight_number", "airline", "flight_status", "departure_airport",
        "arrival_airport", "scheduled_departure", "scheduled_arrival",
        "temperature", "wind_speed", "short_forecast",
        "precipitation_probability", "weather_risk_flag"
    ]

    flights_csv = csv_string_from_rows(flights_headers, flight_rows)
    weather_csv = csv_string_from_rows(weather_headers, weather_rows)
    combined_csv = csv_string_from_rows(combined_headers, combined_rows)

    upload_text(
        blob_service_client,
        container_name,
        f"bronze/flights/dfw_flights_raw_{run_id}.json",
        json.dumps(raw_flights, indent=2),
        "application/json"
    )

    upload_text(
        blob_service_client,
        container_name,
        f"bronze/weather/dfw_weather_raw_{run_id}.json",
        json.dumps(raw_weather, indent=2),
        "application/json"
    )

    upload_text(
        blob_service_client,
        container_name,
        f"silver/flights/dfw_flights_flat_{run_id}.csv",
        flights_csv,
        "text/csv"
    )

    upload_text(
        blob_service_client,
        container_name,
        f"silver/weather/dfw_weather_flat_{run_id}.csv",
        weather_csv,
        "text/csv"
    )

    upload_text(
        blob_service_client,
        container_name,
        f"gold/airport_ops/dfw_airport_ops_{run_id}.csv",
        combined_csv,
        "text/csv"
    )

    logging.info(f"Airport pipeline finished successfully for run_id={run_id}")
