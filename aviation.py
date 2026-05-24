import os
import requests
import json

def fetch_flights():
    api_key = os.getenv("AVIATIONSTACK_API_KEY")

    if not api_key:
        raise ValueError("AVIATIONSTACK_API_KEY is not set")

    base_url = "http://api.aviationstack.com/v1/flights"

    params = {
        "access_key": api_key,
        "arr_iata": "DFW"
    }

    response = requests.get(base_url, params=params)
    data = response.json()

    with open("dfw_flights_raw.json", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    print("Raw flight data saved to dfw_flights_raw.json")
