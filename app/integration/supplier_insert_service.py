from app.database.db_config import get_connection


def save_suppliers(mapped_records: list[dict]):

    db = get_connection()
    cursor = db.cursor()

    created = 0
    updated = 0

    try:
        # Restrict to ONE record only
        for vendor in mapped_records[:1]:

            account_code = vendor.get("SupplierAccountCode")

            if not account_code:
                raise ValueError("SupplierAccountCode is required")

            account_name = vendor.get("AccountDisplayName")

            # Convert mapped values to compatible types
            email = vendor.get("EmailAddress")
            phone = vendor.get("PhoneNumber")
            address = vendor.get("AddressText")
           

            email = str(email) if email is not None else None
            phone = str(phone) if phone is not None else None
            address = str(address) if address is not None else None

            

            # Check existing record
            cursor.execute("""
                SELECT SupplierAccountId
                FROM dev.Core_SupplierAccounts
                WHERE SupplierAccountCode = ?
            """, account_code)

            existing = cursor.fetchone()

            if existing:

                cursor.execute("""
                    UPDATE dev.Core_SupplierAccounts
                    SET
                        AccountDisplayName = ?,
                        EmailAddress = ?,
                        PhoneNumber = ?,
                        AddressText = ?,
                        UpdatedAtUtc = SYSUTCDATETIME()
                    WHERE SupplierAccountId = ?
                """,
                    account_name,
                    email,
                    phone,
                    address,
                    existing[0]
                )

                updated += 1

            else:

                cursor.execute("""
                    INSERT INTO dev.Core_SupplierAccounts
                    (
                        SupplierAccountCode,
                        AccountDisplayName,
                        EmailAddress,
                        PhoneNumber,
                        AddressText,
                        
                    )
                    VALUES (?, ?, ?, ?, ?)
                """,
                    account_code,
                    account_name,
                    email,
                    phone,
                    address,
                    
                )

                created += 1

        db.commit()

        return {
            "message": "Supplier synchronization completed",
            "created": created,
            "updated": updated
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()