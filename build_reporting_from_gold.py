import os
import io
import csv
from azure.storage.blob import BlobServiceClient

CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = os.getenv("DATA_CONTAINER", "airport-ops-data")
GOLD_PREFIX = "gold/airport_ops/"
REPORTING_PREFIX = "reporting/"


def csv_string_from_rows(headers, rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def download_csv_rows(blob_service_client, container_name, blob_name):
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
    text = blob_client.download_blob().readall().decode("utf-8")
    return list(csv.DictReader(io.StringIO(text)))


def upload_text(blob_service_client, container_name, blob_name, content):
    blob_client = blob_service_client.get_blob_client(container=container_name, blob=blob_name)
    blob_client.upload_blob(content, overwrite=True)


def main():
    if not CONNECTION_STRING:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING is not set")

    blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
    container_client = blob_service_client.get_container_client(CONTAINER_NAME)

    run_summary_rows = []
    status_summary_rows = []
    airline_summary_rows = []
    hour_summary_rows = []

    blobs = container_client.list_blobs(name_starts_with=GOLD_PREFIX)

    for blob in blobs:
        blob_name = blob.name
        file_name = os.path.basename(blob_name)

        if not file_name.endswith(".csv"):
            continue

        run_id = file_name.replace("dfw_airport_ops_", "").replace(".csv", "")
        rows = download_csv_rows(blob_service_client, CONTAINER_NAME, blob_name)

        total_flights = 0
        high_risk_flights = 0
        status_counts = {}
        airline_counts = {}
        hour_counts = {}

        for row in rows:
            total_flights += 1

            if (row.get("weather_risk_flag") or "").strip() == "High":
                high_risk_flights += 1

            status = (row.get("flight_status") or "Unknown").strip()
            airline = (row.get("airline") or "Unknown").strip()
            scheduled_arrival = (row.get("scheduled_arrival") or "Unknown").strip()
            arrival_hour = scheduled_arrival[:13] if scheduled_arrival != "Unknown" else "Unknown"

            status_counts[status] = status_counts.get(status, 0) + 1
            airline_counts[airline] = airline_counts.get(airline, 0) + 1
            hour_counts[arrival_hour] = hour_counts.get(arrival_hour, 0) + 1

        run_summary_rows.append({
            "run_id": run_id,
            "total_flights": total_flights,
            "high_risk_flights": high_risk_flights
        })

        for status, count in status_counts.items():
            status_summary_rows.append({
                "run_id": run_id,
                "flight_status": status,
                "flight_count": count
            })

        for airline, count in airline_counts.items():
            airline_summary_rows.append({
                "run_id": run_id,
                "airline": airline,
                "flight_count": count
            })

        for arrival_hour, count in hour_counts.items():
            hour_summary_rows.append({
                "run_id": run_id,
                "arrival_hour": arrival_hour,
                "flight_count": count
            })

    run_summary_rows.sort(key=lambda x: x["run_id"])
    status_summary_rows.sort(key=lambda x: (x["run_id"], x["flight_status"]))
    airline_summary_rows.sort(key=lambda x: (x["run_id"], x["airline"]))
    hour_summary_rows.sort(key=lambda x: (x["run_id"], x["arrival_hour"]))

    upload_text(
        blob_service_client,
        CONTAINER_NAME,
        f"{REPORTING_PREFIX}run_summary.csv",
        csv_string_from_rows(
            ["run_id", "total_flights", "high_risk_flights"],
            run_summary_rows
        )
    )

    upload_text(
        blob_service_client,
        CONTAINER_NAME,
        f"{REPORTING_PREFIX}status_summary.csv",
        csv_string_from_rows(
            ["run_id", "flight_status", "flight_count"],
            status_summary_rows
        )
    )

    upload_text(
        blob_service_client,
        CONTAINER_NAME,
        f"{REPORTING_PREFIX}airline_summary.csv",
        csv_string_from_rows(
            ["run_id", "airline", "flight_count"],
            airline_summary_rows
        )
    )

    upload_text(
        blob_service_client,
        CONTAINER_NAME,
        f"{REPORTING_PREFIX}hour_summary.csv",
        csv_string_from_rows(
            ["run_id", "arrival_hour", "flight_count"],
            hour_summary_rows
        )
    )

    print("Reporting files created in Blob under reporting/")


if __name__ == "__main__":
    main()