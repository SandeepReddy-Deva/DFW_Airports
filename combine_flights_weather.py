import csv
import re

def extract_wind_speed(wind_text):
    if not wind_text or wind_text == "Unknown":
        return 0

    numbers = re.findall(r"\d+", wind_text)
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
    elif precip >= 30 or wind_speed >= 10:
        return "Medium"
    else:
        return "Low"

def combine_data():
    weather_lookup = {}

    with open("dfw_weather_flat.csv", "r", encoding="utf-8") as weather_file:
        weather_reader = csv.DictReader(weather_file)

        for row in weather_reader:
            forecast_time = row["forecast_time"]

            if forecast_time == "Unknown":
                continue

            forecast_hour = forecast_time[:13]
            weather_lookup[forecast_hour] = row

    with open("dfw_flights_flat.csv", "r", encoding="utf-8") as flights_file, \
         open("dfw_airport_ops.csv", "w", newline="", encoding="utf-8") as output_file:

        flight_reader = csv.DictReader(flights_file)
        writer = csv.writer(output_file)

        writer.writerow([
            "flight_number",
            "airline",
            "flight_status",
            "departure_airport",
            "arrival_airport",
            "scheduled_departure",
            "scheduled_arrival",
            "temperature",
            "wind_speed",
            "short_forecast",
            "precipitation_probability",
            "weather_risk_flag"
        ])

        for flight in flight_reader:
            scheduled_arrival = flight["scheduled_arrival"]

            if scheduled_arrival == "Unknown":
                continue

            flight_hour = scheduled_arrival[:13]
            weather_row = weather_lookup.get(flight_hour)

            if weather_row:
                precipitation_probability = weather_row["precipitation_probability"]
                wind_speed = weather_row["wind_speed"]
                weather_risk_flag = calculate_weather_risk(precipitation_probability, wind_speed)

                writer.writerow([
                    flight["flight_number"],
                    flight["airline"],
                    flight["flight_status"],
                    flight["departure_airport"],
                    flight["arrival_airport"],
                    flight["scheduled_departure"],
                    flight["scheduled_arrival"],
                    weather_row["temperature"],
                    wind_speed,
                    weather_row["short_forecast"],
                    precipitation_probability,
                    weather_risk_flag
                ])

    print("Combined airport operations file created")
