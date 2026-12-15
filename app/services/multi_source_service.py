"""Join multiple source APIs and apply saved mappings to one standard table."""
from fastapi import HTTPException

from app.services.entity_service import fetch_entity_records
from app.services.integration_service import target_identifier
from app.services.mapping_service import get_all_mappings


def record_key(record, fields):
    if not isinstance(record, dict):
        raise ValueError("Source record is not an object")
    values = []
    for field in fields:
        if field not in record or record[field] is None or record[field] == "":
            raise ValueError(f"Missing join field: {field}")
        value = record[field]
        if not isinstance(value, (str, int, float, bool)):
            raise ValueError(f"Join field must be a scalar: {field}")
        # Preserve type and exact value; composite fields are matched in order.
        values.append((type(value).__name__, value))
    return tuple(values)


def join_and_map(mappings, sources, primary_source, records_by_source):
    """Join one-to-one sources by explicit keys; omit incomplete output rows."""
    configs = {source.source_table.casefold(): source for source in sources}
    primary = primary_source.casefold()
    fields = {}
    for mapping in mappings:
        field = mapping["StandardTableField"]
        if field.casefold() in fields:
            raise HTTPException(409, f"Multiple source mappings target the same field: {field}")
        fields[field.casefold()] = mapping

    indexes = {}
    errors = []
    for source, config in configs.items():
        index = {}
        for position, record in enumerate(records_by_source[source]):
            try:
                key = record_key(record, config.join_fields)
            except ValueError as exc:
                errors.append({"source_table": config.source_table,
                               "record_index": position, "message": str(exc)})
                continue
            if key in index:
                raise HTTPException(409, f"Duplicate join key in {config.source_table}; configure a unique composite key")
            index[key] = (position, record)
        indexes[source] = index

    rows = []
    for key, (position, _) in indexes[primary].items():
        missing_sources = [configs[source].source_table for source in configs
                           if key not in indexes[source]]
        if missing_sources:
            errors.append({"record_index": position, "missing_sources": missing_sources})
            continue
        row = {}
        missing_fields = []
        for mapping in fields.values():
            source = mapping["SourceTable"].casefold()
            record = indexes[source][key][1]
            field = mapping["SourceField"]
            if field not in record:
                missing_fields.append(f"{mapping['SourceTable']}.{field}")
            else:
                row[mapping["StandardTableField"]] = record[field]
        if missing_fields:
            errors.append({"record_index": position, "missing_source_fields": missing_fields})
        else:
            rows.append(row)
    return rows, errors


def integrate_standard_table(request):
    target = target_identifier(request.standard_table)
    mappings = [mapping for mapping in get_all_mappings()
                if target_identifier(mapping["StandardTable"]).casefold() == target.casefold()]
    if not mappings:
        raise HTTPException(404, "No saved mappings found for the standard table")
    configured = {source.source_table.casefold() for source in request.sources}
    if len(configured) != len(request.sources):
        raise HTTPException(400, "Each source table must be configured only once")
    required = {mapping["SourceTable"].casefold() for mapping in mappings}
    if configured != required:
        raise HTTPException(400, {"message": "Configure exactly the source tables used by saved mappings",
                                  "missing_sources": sorted(required - configured),
                                  "unused_sources": sorted(configured - required)})
    if request.primary_source.casefold() not in configured:
        raise HTTPException(400, "Primary source must be one of the configured source tables")
    if len({len(source.join_fields) for source in request.sources}) != 1:
        raise HTTPException(400, "All sources must use the same number of join fields in matching order")

    records = {source.source_table.casefold(): fetch_entity_records(source.entity, source.company)
               for source in request.sources}
    rows, errors = join_and_map(mappings, request.sources, request.primary_source, records)
    return {"status": "partial_success" if errors else "success",
            "standard_table": target,
            "primary_source": request.primary_source,
            "source_record_counts": {source.source_table: len(records[source.source_table.casefold()])
                                     for source in request.sources},
            "mapping_count": len(mappings), "mapped_record_count": len(rows),
            "data": {target: rows}, "errors": errors}