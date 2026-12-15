from fastapi import APIRouter

from app.integration.supplier_sync_service import (
    preview_supplier_sync
)

from app.integration.supplier_sync_service import sync_suppliers

router = APIRouter(
    prefix="/integration",
    tags=["ERP Integration"]
)


@router.post("/suppliers/preview")
def preview_suppliers():

    return preview_supplier_sync()




@router.post("/suppliers/sync")
def sync_vendor_records():

    return sync_suppliers()