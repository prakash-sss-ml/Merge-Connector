def transform_records(records, mappings):

    if not mappings:
        raise ValueError("No field mappings configured")

    transformed_records = []

    for record in records:

        standard_record = {}

        for mapping in mappings:

            source_field = mapping["SourceField"]
            target_field = mapping["StandardTableField"]

            if source_field in record:

                standard_record[target_field] = (
                    record[source_field]
                )

        transformed_records.append(standard_record)

    return transformed_records