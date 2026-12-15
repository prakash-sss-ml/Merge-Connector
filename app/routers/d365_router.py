
import logging
import requests

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.d365_service import get_table_json, get_table_names,get_vendor_details

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/tables",
    tags=["D365 Tables"]
)


class TableRequest(BaseModel):
    TableName: str = ""


@router.post("/get-table-json")
def fetch_table_json(request: TableRequest):

    try:
        result = get_table_json(request.TableName)

        return {
            "status": "success",
            "data": result
        }

    except requests.exceptions.HTTPError as exc:
        response = exc.response

        status_code = (
            response.status_code
            if response is not None
            else 502
        )

        logger.error(
            "D365 returned HTTP %s",
            status_code
        )

        raise HTTPException(
            status_code=502,
            detail={
                "message": "D365 returned an HTTP error",
                "d365_status_code": status_code
            }
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="D365 request timed out"
        )

    except requests.exceptions.SSLError:
        raise HTTPException(
            status_code=502,
            detail=(
                "D365 TLS certificate verification failed. Set D365_CA_BUNDLE "
                "to a PEM file containing the trusted D365 certificate or its "
                "issuing CA certificate, then restart the backend."
            )
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to D365"
        )

    except Exception:
        logger.exception("Unexpected D365 integration error")
        raise HTTPException(
            status_code=500,
            detail="Internal D365 integration error"
        )


@router.get("/get-table-names")
def fetch_table_names():

    try:
        result = get_table_names()

        return {
            "status": "success",
            "data": result
        }

    except requests.exceptions.HTTPError as exc:
        response = exc.response

        status_code = (
            response.status_code
            if response is not None
            else 502
        )

        logger.error(
            "D365 returned HTTP %s",
            status_code
        )

        raise HTTPException(
            status_code=502,
            detail={
                "message": "D365 returned an HTTP error",
                "d365_status_code": status_code
            }
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="D365 request timed out"
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to D365"
        )

    except Exception:
        logger.exception("Unexpected D365 integration error")
        raise HTTPException(
            status_code=500,
            detail="Internal D365 integration error"
        )

@router.get("/vendordetails")
def fetch_vendor_details():

    try:
        result = get_vendor_details()

        return {
            "status": "success",
            "data": result
        }

    except requests.exceptions.HTTPError as exc:
        response = exc.response

        status_code = (
            response.status_code
            if response is not None
            else 502
        )

        logger.error(
            "D365 returned HTTP %s",
            status_code
        )

        raise HTTPException(
            status_code=502,
            detail={
                "message": "D365 returned an HTTP error",
                "d365_status_code": status_code
            }
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="D365 request timed out"
        )

    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Unable to connect to D365"
        )

    except Exception:
        logger.exception("Unexpected D365 integration error")
        raise HTTPException(
            status_code=500,
            detail="Internal D365 integration error"
        )