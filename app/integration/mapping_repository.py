from app.database.db_config import get_connection


def get_vendor_mappings():

    db = get_connection()

    try:
        cursor = db.cursor()

        cursor.execute("""
            SELECT
                MappingId,
                SourceTable,
                SourceField,
                StandardTable,
                StandardTableField
            FROM dbo.ERPFieldMapping
            WHERE StandardTable = ?
            ORDER BY MappingId
        """, "dev.Core_SupplierAccounts")

        columns = [
            column[0]
            for column in cursor.description
        ]

        mappings = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

        return mappings

    finally:
        db.close()