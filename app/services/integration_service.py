"""Transform D365 vendor records using saved ERP field mappings."""
import json

from fastapi import HTTPException

from app.services.d365_service import get_vendor_details
from app.services.mapping_service import get_all_mappings


def target_identifier(name):
    return name if "." in name else f"dbo.{name}"


def transform_vendor_records(records, mappings):
    """Return complete mapped rows; reject rows with missing mapped fields."""
    groups = {}
    for mapping in mappings:
        target = target_identifier(mapping["StandardTable"])
        fields = groups.setdefault(target, {})
        field = mapping["StandardTableField"]
        if field.casefold() in {name.casefold() for name in fields}:
            raise HTTPException(409, f"Multiple mappings found for {target}.{field}")
        fields[field] = mapping["SourceField"]

    output = {target: [] for target in groups}
    errors = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            errors.append({"record_index": index, "message": "Vendor record is not an object"})
            continue
        for target, fields in groups.items():
            missing = [source for source in fields.values() if source not in record]
            if missing:
                errors.append({
                    "record_index": index,
                    "standard_table": target,
                    "missing_source_fields": sorted(set(missing)),
                })
                continue
            output[target].append({field: record[source] for field, source in fields.items()})
    return output, errors


def integrate_vendors(source_table="vendtable", standard_table=None):
    mappings = [
        mapping for mapping in get_all_mappings()
        if mapping["SourceTable"].casefold() == source_table.casefold()
        and (standard_table is None or
             target_identifier(mapping["StandardTable"]).casefold()
             == target_identifier(standard_table).casefold())
    ]
    if not mappings:
        raise HTTPException(404, "No saved field mappings found for the selected source and target")

    data = get_vendor_details()
    for _ in range(20):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError as exc:
                raise HTTPException(502, "D365 returned invalid vendor JSON") from exc
        elif isinstance(data, dict) and "status" in data:
            if str(data["status"]).casefold() != "success":
                raise HTTPException(502, "D365 returned a vendor error response")
            data = data.get("data")
        else:
            break
    else:
        raise HTTPException(502, "D365 vendor response has too many encoding layers")

    next_link = data.get("@odata.nextLink") if isinstance(data, dict) else None
    records = data.get("value") if isinstance(data, dict) else data
    if not isinstance(records, list):
        raise HTTPException(502, "D365 vendor response must contain a list in value")

    output, errors = transform_vendor_records(records, mappings)
    return {
        "status": "partial_success" if errors else "success",
        "source_table": source_table,
        "source_record_count": len(records),
        "mapping_count": len(mappings),
        "mapped_record_counts": {table: len(rows) for table, rows in output.items()},
        "data": output,
        "errors": errors,
        "has_more_pages": bool(next_link),
        "next_link": next_link,
    }