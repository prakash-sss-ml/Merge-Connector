import unittest
from types import SimpleNamespace

from fastapi import HTTPException
from app.services.multi_source_service import join_and_map


class MultiSourceMappingTests(unittest.TestCase):
    def setUp(self):
        self.sources = [
            SimpleNamespace(source_table="VendTable", join_fields=["AccountNum", "dataAreaId"]),
            SimpleNamespace(source_table="VendorAddress", join_fields=["VendorAccount", "Company"]),
        ]
        self.mappings = [
            {"SourceTable": "VendTable", "SourceField": "Name", "StandardTableField": "SupplierName"},
            {"SourceTable": "VendorAddress", "SourceField": "City", "StandardTableField": "City"},
        ]
        self.records = {
            "vendtable": [{"AccountNum": "V1", "dataAreaId": "USMF", "Name": "Vendor 1"}],
            "vendoraddress": [{"VendorAccount": "V1", "Company": "USMF", "City": "Seattle"}],
        }

    def test_combines_fields_from_both_sources(self):
        rows, errors = join_and_map(self.mappings, self.sources, "VendTable", self.records)
        self.assertEqual(rows, [{"SupplierName": "Vendor 1", "City": "Seattle"}])
        self.assertEqual(errors, [])

    def test_same_account_in_different_company_does_not_match(self):
        self.records["vendoraddress"][0]["Company"] = "DEMF"
        rows, errors = join_and_map(self.mappings, self.sources, "VendTable", self.records)
        self.assertEqual(rows, [])
        self.assertEqual(errors[0]["missing_sources"], ["VendorAddress"])

    def test_duplicate_source_key_is_rejected(self):
        self.records["vendoraddress"] *= 2
        with self.assertRaises(HTTPException) as caught:
            join_and_map(self.mappings, self.sources, "VendTable", self.records)
        self.assertEqual(caught.exception.status_code, 409)

    def test_missing_mapped_field_is_reported_but_null_is_preserved(self):
        del self.records["vendoraddress"][0]["City"]
        rows, errors = join_and_map(self.mappings, self.sources, "VendTable", self.records)
        self.assertEqual(rows, [])
        self.assertEqual(errors[0]["missing_source_fields"], ["VendorAddress.City"])
        self.records["vendoraddress"][0]["City"] = None
        rows, errors = join_and_map(self.mappings, self.sources, "VendTable", self.records)
        self.assertIsNone(rows[0]["City"])
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()