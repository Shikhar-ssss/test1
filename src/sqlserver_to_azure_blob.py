"""Extract data from SQL Server and upload to Azure Blob Storage."""
import os
import csv
import io
import pyodbc
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv
ishita the greatest
load_dotenv()

SQL_CONN = os.getenv(
    "MSSQL_CONNECTION_STRING",
    "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=MyDb;UID=user;PWD=pass",
)
SQL_QUERY = os.getenv("EXTRACT_SQL", "SELECT TOP 1000 * FROM dbo.MyTable")
BLOB_CONN = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER = os.getenv("AZURE_BLOB_CONTAINER", "exports")
BLOB_NAME = os.getenv("AZURE_BLOB_NAME", "export.csv")


def fetch_rows():
    with pyodbc.connect(SQL_CONN, timeout=60) as conn:
        cursor = conn.cursor()
        cursor.execute(SQL_QUERY)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
    return columns, rows


def rows_to_csv(columns, rows):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns)
    for row in rows:
        writer.writerow(list(row))
    return buf.getvalue().encode("utf-8")


def upload_bytes(data: bytes):
    if not BLOB_CONN:
        raise RuntimeError("Set AZURE_STORAGE_CONNECTION_STRING in .env")
    client = BlobServiceClient.from_connection_string(BLOB_CONN)
    container = client.get_container_client(CONTAINER)
    try:
        container.create_container()
    except Exception:
        pass
    container.upload_blob(name=BLOB_NAME, data=data, overwrite=True)
    return f"{CONTAINER}/{BLOB_NAME}"


def main():
    columns, rows = fetch_rows()
    payload = rows_to_csv(columns, rows)
    path = upload_bytes(payload)
    print(f"Uploaded {len(rows)} rows to blob: {path}")


if __name__ == "__main__":
    main()
