import json
import csv
from datetime import datetime

def flatten_flights():
    with open("dfw_flights_raw.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    flights = data.get("data", [])
    ingestion_time = datetime.now().isoformat()

    with open("dfw_flights_flat.csv", "w", newline="", encoding="utf-8") as outfile:
        writer = csv.writer(outfile)

        writer.writerow([
            "flight_number",
            "airline",
            "flight_status",
            "departure_airport",
            "arrival_airport",
            "scheduled_departure",
            "scheduled_arrival",
            "ingestion_time"
        ])

        for flight in flights:
            flight_number = flight.get("flight", {}).get("iata") or "Unknown"
            airline = flight.get("airline", {}).get("name") or "Unknown"
            flight_status = flight.get("flight_status") or "Unknown"
            departure_airport = flight.get("departure", {}).get("airport") or "Unknown"
            arrival_airport = flight.get("arrival", {}).get("airport") or "Unknown"
            scheduled_departure = flight.get("departure", {}).get("scheduled") or "Unknown"
            scheduled_arrival = flight.get("arrival", {}).get("scheduled") or "Unknown"

            if flight_number == "Unknown" and airline == "Unknown":
                continue

            writer.writerow([
                flight_number,
                airline,
                flight_status,
                departure_airport,
                arrival_airport,
                scheduled_departure,
                scheduled_arrival,
                ingestion_time
            ])

    print("Flat flight CSV created")
