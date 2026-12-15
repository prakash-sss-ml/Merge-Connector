import os
import requests
import msal
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("D365_BASE_URL").rstrip("/")
TENANT_ID = os.getenv("TENANT_ID")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")


def get_access_token():

    app = msal.ConfidentialClientApplication(
        client_id=CLIENT_ID,
        authority=f"https://login.microsoftonline.com/{TENANT_ID}",
        client_credential=CLIENT_SECRET
    )

    result = app.acquire_token_for_client(
        scopes=[f"{BASE_URL}/.default"]
    )

    if "access_token" not in result:
        raise Exception(
            result.get("error_description", "Token generation failed")
        )

    

    return result["access_token"]


    