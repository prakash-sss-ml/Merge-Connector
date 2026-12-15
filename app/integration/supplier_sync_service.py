from app.integration.d365_connector import fetch_d365_vendors
from app.integration.mapping_repository import get_vendor_mappings
from app.integration.mapping_engine import transform_records

from app.integration.supplier_insert_service import save_suppliers


def preview_supplier_sync():

    # Step 1: Fetch D365 API data
    vendors = fetch_d365_vendors()

    # Step 2: Read saved field mappings
    mappings = get_vendor_mappings()

    # Step 3: Transform vendor records
    standard_data = transform_records(
        vendors,
        mappings
    )

    return {
        "source": "D365",
        "source_entity": "SSS_Vendors",
        "target_table": "dev.Core_SupplierAccounts",
        "total_records": len(standard_data),
        "data": standard_data[:20]
    }



def sync_suppliers():

    # Step 1: Fetch D365 data
    vendors = fetch_d365_vendors()

    if not vendors:
        return {
            "message": "No vendors found",
            "created": 0,
            "updated": 0
        }

    # Step 2: Restrict to ONLY ONE vendor
    vendors = vendors[:1]

    # Step 3: Read saved mappings
    mappings = get_vendor_mappings()

    # Step 4: Transform one vendor
    mapped_records = transform_records(
        vendors,
        mappings
    )

    # Step 5: Insert/update one vendor
    result = save_suppliers(mapped_records)

    return result