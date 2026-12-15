from app.database.db_config import get_connection


def Tablenames():
    db = get_connection()
    try:
        cursor = db.cursor()
        cursor.execute("""
            SELECT TABLE_SCHEMA, TABLE_NAME
            FROM INFORMATION_SCHEMA.TABLES
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_SCHEMA, TABLE_NAME
        """)
        return [
            {"TABLE_SCHEMA": row[0], "TABLE_NAME": row[1]}
            for row in cursor.fetchall()
        ]
    finally:
        db.close()
