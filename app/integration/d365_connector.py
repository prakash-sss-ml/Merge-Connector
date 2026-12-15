from app.services.d365_service import get_vendor_details


def fetch_d365_vendors():

    response = get_vendor_details()

    # Standard OData response
    if isinstance(response, dict):

        if "value" in response:
            records = response["value"]

        else:
            records = [response]

    elif isinstance(response, list):
        records = response

    else:
        raise ValueError("Unexpected D365 response format")

    if not isinstance(records, list):
        raise ValueError("D365 vendor records must be a list")

    return records