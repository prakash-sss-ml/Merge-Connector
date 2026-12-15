import json
import os
import requests
from dotenv import load_dotenv

from app.services.auth_service import get_access_token

load_dotenv()

BASE_URL = os.getenv("D365_BASE_URL").rstrip("/")


def get_table_json(table_name: str = ""):

    token = get_access_token()

    url = (
        f"{BASE_URL}/api/services/"
        "SSS_TableMasterServiceGroup/"
        "SSS_TableMasterService/"
        "getTableJson"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {
        "_request": {
            "TableName": table_name
        }
    }

    response = requests.post(
        url=url,
        headers=headers,
        json=payload,
        verify=False,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()
    # Custom D365 services can serialize their JSON result as a string.
    for _ in range(10):
        if not isinstance(result, str):
            return result
        result = json.loads(result)
    raise ValueError("D365 response contains too many JSON encoding layers")

def get_table_names():

    token = get_access_token()

    url = (
        f"{BASE_URL}/data/SystemTableIdTableEntities"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    

    response = requests.get(
        url=url,
        headers=headers,
        verify=False,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()
    # Custom D365 services can serialize their JSON result as a string.
    for _ in range(10):
        if not isinstance(result, str):
            return result
        result = json.loads(result)
    raise ValueError("D365 response contains too many JSON encoding layers")



def get_vendor_details():

    token = get_access_token()

    url = (
        f"{BASE_URL}/data/SSS_Vendors?cross-company=true&$filter=dataAreaId%20eq%20%27USMF%27"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    

    response = requests.get(
        url=url,
        headers=headers,
        verify=False,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()
    # Custom D365 services can serialize their JSON result as a string.
    for _ in range(10):
        if not isinstance(result, str):
            return result
        result = json.loads(result)
    raise ValueError("D365 response contains too many JSON encoding layers")

