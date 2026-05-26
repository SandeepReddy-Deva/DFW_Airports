# DFW Airports Data Pipeline

Python project for collecting Dallas/Fort Worth International Airport flight and weather data, flattening it into CSV outputs, and running the workflow as an Azure Functions timer trigger.

## What it does

- Pulls arriving DFW flight data from the Aviationstack API.
- Pulls hourly weather forecast data from the National Weather Service API.
- Flattens raw JSON responses into CSV files.
- Combines flight and weather data into a reporting dataset.
- Uploads raw and processed outputs to Azure Blob Storage when run through the Azure Function.

## Project files

| File | Purpose |
| --- | --- |
| `function_app.py` | Azure Functions timer-triggered pipeline. Runs every 5 minutes and on startup. |
| `aviation.py` | Standalone script for fetching raw Aviationstack flight data. |
| `weather_ingest.py` | Standalone script for fetching raw weather data. |
| `flatten_flights.py` | Converts raw flight JSON into a flat CSV. |
| `flatten_weather.py` | Converts raw weather JSON into a flat CSV. |
| `combine_flights_weather.py` | Combines flight and weather outputs. |
| `build_reporting_from_gold.py` | Builds the final reporting CSV. |
| `dfw_*` files | Sample raw and processed DFW airport datasets. |
| `host.json` | Azure Functions host configuration. |
| `requirements.txt` | Python package dependencies. |

## Requirements

- Python 3.10 or later
- Azure Functions Core Tools
- Azure Storage account
- Aviationstack API key

Install dependencies:

```bash
pip install -r requirements.txt
```

## Local configuration

Create a `local.settings.json` file for local Azure Functions development. This file is intentionally ignored by Git because it contains secrets.

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "<your-storage-connection-string>",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AVIATIONSTACK_API_KEY": "<your-aviationstack-api-key>"
  }
}
```

## Run locally

Run the Azure Functions pipeline:

```bash
func start
```

Run standalone ingestion scripts:

```bash
python aviation.py
python weather_ingest.py
python flatten_flights.py
python flatten_weather.py
python combine_flights_weather.py
python build_reporting_from_gold.py
```

## Outputs

The pipeline creates raw JSON, flattened CSV, and reporting CSV outputs for DFW airport operations. In Azure Functions mode, outputs are also written to Azure Blob Storage.

## Security

Do not commit `local.settings.json`, API keys, storage connection strings, or other credentials. The included `.gitignore` excludes local settings, virtual environments, caches, and Azure Functions build artifacts.
