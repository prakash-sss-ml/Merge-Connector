from fastapi import HTTPException
from app.database.db_config import get_connection


# --------------------------------------------------
# VALIDATE STANDARD TABLE AND COLUMN
# --------------------------------------------------

def validate_standard_field(db, table_name, field_name):

    # Existing unqualified mappings refer to dbo; new targets can include schema.
    if "." in table_name:
        schema_name, table_name = table_name.split(".", 1)
    else:
        schema_name = "dbo"

    cursor = db.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = ?
          AND TABLE_NAME = ?
          AND COLUMN_NAME = ?
    """, schema_name, table_name, field_name)

    exists = cursor.fetchone()[0]

    if not exists:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid standard table or column: "
                f"{schema_name}.{table_name}.{field_name}"
            )
        )


# --------------------------------------------------
# CREATE MAPPING
# --------------------------------------------------

def create_mapping(payload):

    db = get_connection()

    try:
        validate_standard_field(
            db,
            payload.standard_table,
            payload.standard_table_field
        )

        cursor = db.cursor()

        cursor.execute("""
            SELECT MappingId
            FROM dbo.ERPFieldMapping
            WHERE StandardTable = ?
              AND StandardTableField = ?
              AND SourceTable = ?
        """,
            payload.standard_table,
            payload.standard_table_field,
            payload.source_table
        )

        existing = cursor.fetchone()

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Mapping already exists for this target field"
            )

        cursor.execute("""
            INSERT INTO dbo.ERPFieldMapping
            (
                StandardTable,
                StandardTableField,
                SourceTable,
                SourceField
            )
            OUTPUT INSERTED.MappingId
            VALUES (?, ?, ?, ?)
        """,
            payload.standard_table,
            payload.standard_table_field,
            payload.source_table,
            payload.source_field
        )

        mapping_id = cursor.fetchone()[0]

        db.commit()

        return {
            "message": "Mapping created successfully",
            "mapping_id": mapping_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create mapping"
        ) from exc

    finally:
        db.close()


# --------------------------------------------------
# GET ALL MAPPINGS
# --------------------------------------------------

def get_all_mappings():

    db = get_connection()

    try:
        cursor = db.cursor()

        cursor.execute("""
            SELECT
                MappingId,
                StandardTable,
                StandardTableField,
                SourceTable,
                SourceField,
                Created,
                Updated
            FROM dbo.ERPFieldMapping
            ORDER BY MappingId DESC
        """)

        columns = [
            column[0]
            for column in cursor.description
        ]

        records = []

        for row in cursor.fetchall():

            item = dict(zip(columns, row))

            for key in ("Created", "Updated"):
                if item[key] is not None:
                    item[key] = item[key].isoformat()

            records.append(item)

        return records

    finally:
        db.close()


# --------------------------------------------------
# UPDATE MAPPING
# --------------------------------------------------

def update_mapping(mapping_id, payload):

    db = get_connection()

    try:
        validate_standard_field(
            db,
            payload.standard_table,
            payload.standard_table_field
        )

        cursor = db.cursor()

        cursor.execute("""
            SELECT MappingId
            FROM dbo.ERPFieldMapping
            WHERE MappingId = ?
        """, mapping_id)

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Mapping not found"
            )

        cursor.execute("""
            SELECT MappingId
            FROM dbo.ERPFieldMapping
            WHERE StandardTable = ?
              AND StandardTableField = ?
              AND SourceTable = ?
              AND MappingId <> ?
        """,
            payload.standard_table,
            payload.standard_table_field,
            payload.source_table,
            mapping_id
        )

        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="Another mapping already uses this target field"
            )

        cursor.execute("""
            UPDATE dbo.ERPFieldMapping
            SET
                StandardTable = ?,
                StandardTableField = ?,
                SourceTable = ?,
                SourceField = ?,
                Updated = SYSDATETIME()
            WHERE MappingId = ?
        """,
            payload.standard_table,
            payload.standard_table_field,
            payload.source_table,
            payload.source_field,
            mapping_id
        )

        db.commit()

        return {
            "message": "Mapping updated successfully",
            "mapping_id": mapping_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to update mapping"
        ) from exc

    finally:
        db.close()


# --------------------------------------------------
# DELETE MAPPING
# --------------------------------------------------

def delete_mapping(mapping_id):

    db = get_connection()

    try:
        cursor = db.cursor()

        cursor.execute("""
            DELETE FROM dbo.ERPFieldMapping
            WHERE MappingId = ?
        """, mapping_id)

        if cursor.rowcount == 0:
            db.rollback()
            raise HTTPException(
                status_code=404,
                detail="Mapping not found"
            )

        db.commit()

        return {
            "message": "Mapping deleted successfully",
            "mapping_id": mapping_id
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to delete mapping"
        ) from exc

    finally:
        db.close()