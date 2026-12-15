import os
from pathlib import Path

import pyodbc
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def get_connection():
    settings = {
        "DRIVER": os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
        "SERVER": os.environ["DB_SERVER"],
        "UID": os.environ["DB_USER"],
        "PWD": os.environ["DB_PASSWORD"],
        "Encrypt": os.getenv("DB_ENCRYPT", "yes"),
        "TrustServerCertificate": os.getenv("DB_TRUST_SERVER_CERTIFICATE", "no"),
    }
    if os.getenv("DB_DATABASE"):
        settings["DATABASE"] = os.environ["DB_DATABASE"]

    # Quote values so special characters in passwords work with ODBC.
    connection_string = ";".join(
        key + "={" + value.replace("}", "}}") + "}"
        for key, value in settings.items()
    )
    connection = pyodbc.connect(connection_string, timeout=30)
    print("Database connected successfully.")
    return connection


if __name__ == "__main__":
    connection = get_connection()
    connection.close()
