
import json
import os
import requests
import streamlit as st


# ================================================
# CONFIGURATION
# ================================================

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


st.set_page_config(
    page_title="ERP Field Mapping",
    page_icon="🔗",
    layout="wide"
)


st.title("ERP Field Mapping")
st.caption(
    "Map D365 / Oracle ERP fields to your "
    "standard SQL Server database fields"
)


# ================================================
# API HELPER
# ================================================

def call_api(method, endpoint, payload=None):

    try:
        response = requests.request(
            method=method,
            url=f"{API_BASE_URL}{endpoint}",
            json=payload,
            timeout=90
        )

        if not response.ok:

            try:
                detail = response.json().get(
                    "detail",
                    response.text
                )

            except ValueError:
                detail = response.text

            st.error(
                f"API Error {response.status_code}: "
                f"{detail}"
            )

            return None

        if response.status_code == 204:
            return {}

        try:
            return response.json()
        except ValueError:
            st.error("API returned invalid JSON.")
            return None

    except requests.RequestException as exc:

        st.error(
            f"Cannot connect to FastAPI: {exc}"
        )

        return None


# ================================================
# HELPER FUNCTIONS
# ================================================

def load_tables():

    result = call_api(
        "GET",
        "/tables"
    )

    return result if isinstance(result, list) else []


def load_columns(table_name, schema_name="dbo"):

    result = call_api(
        "POST",
        "/tables/columns",
        {
            "table_name": table_name,
            "schema_name": schema_name
        }
    )

    return result if isinstance(result, list) else []



def load_erp_tables():

    if "erp_table_names" in st.session_state:
        return st.session_state["erp_table_names"]

    data = call_api("GET", "/tables/get-table-names")
    if data is None:
        return []
    for _ in range(20):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                st.error("D365 returned invalid table names JSON.")
                return []
        elif isinstance(data, dict) and "status" in data:
            if str(data["status"]).casefold() != "success":
                st.error(str(data.get("message", "D365 table names request failed.")))
                return []
            data = data.get("data")
        else:
            break
    else:
        st.error("D365 table names response contains too many encoding layers.")
        return []

    if isinstance(data, dict):
        data = data.get("value", data.get("TableNames", data.get("tables", data)))
    if not isinstance(data, list):
        st.error("D365 table names response must contain a list of tables.")
        return []

    names = []
    for record in data:
        name = record if isinstance(record, str) else None
        if isinstance(record, dict):
            values = {key.replace("_", "").casefold(): value
                      for key, value in record.items()}
            for key in ("tablename", "aotname", "name"):
                if isinstance(values.get(key), str) and values[key].strip():
                    name = values[key]
                    break
        if isinstance(name, str) and name.strip():
            names.append(name.strip())

    names = sorted(set(names), key=str.casefold)
    if names:
        st.session_state["erp_table_names"] = names
    elif data:
        st.error("D365 table records do not contain a TableName or Name field.")
    return names

def load_erp_columns(table_name):

    result = call_api(
        "POST",
        "/tables/get-table-json",
        {"TableName": table_name}
    )

    if result is None:
        return []

    # Unwrap both the FastAPI envelope and the D365 service envelope.
    data = result
    for _ in range(20):
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                st.error("D365 returned invalid table JSON.")
                return []
        elif isinstance(data, dict) and "status" in data:
            if str(data["status"]).lower() != "success":
                st.error(str(data.get("message", "D365 request failed.")))
                return []
            if "data" not in data:
                st.error("D365 response is missing table data.")
                return []
            data = data["data"]
        else:
            break
    else:
        st.error("D365 response contains too many JSON encoding layers.")
        return []

    # with st.expander("D365 API response"):
    #     st.json(data)

    if isinstance(data, dict):
        table_fields = next(
            (fields for name, fields in data.items()
             if name.casefold() == table_name.casefold()),
            None
        )
        if isinstance(table_fields, (list, dict)):
            data = table_fields
        elif isinstance(data.get("value"), list):
            data = data["value"]

    # D365 metadata may use ColumnName or SQL-style COLUMN_NAME.
    def metadata_column(record):
        if isinstance(record, dict):
            for key, value in record.items():
                if key.replace("_", "").casefold() == "columnname":
                    return value
        return None

    if isinstance(data, dict) and metadata_column(data) is not None:
        data = [data]

    if isinstance(data, list):
        is_metadata = any(
            isinstance(record, dict) and any(
                key.replace("_", "").casefold() == "columnname"
                for key in record
            )
            for record in data
        )
        if is_metadata:
            return list(dict.fromkeys(
                name for record in data
                for name in [metadata_column(record)]
                if isinstance(name, str) and name.strip()
            ))
        return list(dict.fromkeys(
            field
            for record in data
            if isinstance(record, dict)
            for field in record
            if not field.startswith("@")
        ))

    if isinstance(data, dict):
        return [field for field in data if not field.startswith("@")]

    st.error("D365 returned an unsupported table JSON format.")
    return []



def load_mappings():

    result = call_api(
        "GET",
        "/mappings"
    )

    return result if isinstance(result, list) else []


def display_records(records):

    if not records:
        st.info("No records available")
        return

    for index, record in enumerate(records, start=1):

        with st.expander(
            f"Record {index}",
            expanded=(index == 1)
        ):

            for key, value in record.items():

                col1, col2 = st.columns([1, 2])

                col1.markdown(f"**{key}**")
                col2.write(
                    str(value)
                    if value is not None
                    else "-"
                )


def table_identifier(row):

    return (
        f"{row['TABLE_SCHEMA']}."
        f"{row['TABLE_NAME']}"
    )


# ================================================
# SIDEBAR
# ================================================

with st.sidebar:

    st.header("ERP Integration")

    st.markdown("""
    **POC Steps**

    1. Explore standard tables
    2. Select source ERP fields
    3. Map source to standard
    4. Save mapping
    5. View or update mappings
    """)

    st.divider()

    st.info(f"Backend: {API_BASE_URL}")


# ================================================
# LOAD INITIAL DATA
# ================================================

tables = load_tables()

mappings = load_mappings()


# ================================================
# TABS
# ================================================

tab1, tab2, tab3 = st.tabs([
    "1. Explore Tables",
    "2. Field Mapping",
    "3. Saved Mappings"
])


# ================================================
# TAB 1 - EXPLORE DATABASE
# ================================================

with tab1:

    st.subheader("SQL Server Database Explorer")

    if tables:

        options = [
            table_identifier(row)
            for row in tables
        ]

        selected = st.selectbox(
            "Select Standard Table",
            options,
            key="explore_table"
        )

        schema_name, table_name = selected.split(
            ".",
            1
        )

        st.markdown(
            f"**Selected Table:** {selected}"
        )

        columns = load_columns(
            table_name,
            schema_name
        )

        if columns:

            st.write(
                f"Total Columns: {len(columns)}"
            )

            for column in columns:

                with st.expander(
                    column["COLUMN_NAME"]
                ):

                    st.write(
                        "Data Type:",
                        column["DATA_TYPE"]
                    )

                    st.write(
                        "Max Length:",
                        column[
                            "CHARACTER_MAXIMUM_LENGTH"
                        ]
                    )

                    st.write(
                        "Nullable:",
                        column["IS_NULLABLE"]
                    )

                    st.write(
                        "Default:",
                        column["COLUMN_DEFAULT"]
                    )

    else:
        st.warning(
            "No database tables found."
        )


# ================================================
# TAB 2 - CREATE FIELD MAPPING
# ================================================

with tab2:

    st.subheader("Configure ERP Field Mapping")

    if not tables:

        st.warning(
            "Standard database tables not available."
        )

    else:

        left, right = st.columns(2)

        # ----------------------------------------
        # STANDARD DATABASE
        # ----------------------------------------

        with left:

            st.markdown(
                "### Standard Database"
            )

            standard_options = [
                table_identifier(row)
                for row in tables
            ]

            standard_selected = st.selectbox(
                "Standard Table",
                standard_options,
                key="standard_table"
            )

            standard_schema, standard_table = (
                standard_selected.split(".", 1)
            )

            standard_columns = load_columns(
                standard_table,
                standard_schema
            )

            standard_fields = [
                column["COLUMN_NAME"]
                for column in standard_columns
            ]

            standard_field = st.selectbox(
                "Standard Table Field",
                standard_fields,
                key="standard_field"
            ) if standard_fields else None

            if standard_field:

                selected_info = next(
                    (
                        column
                        for column in standard_columns
                        if column["COLUMN_NAME"]
                        == standard_field
                    ),
                    None
                )

                if selected_info:

                    st.caption(
                        "Data Type: "
                        f"{selected_info['DATA_TYPE']}"
                    )

        # ----------------------------------------
        # SOURCE ERP
        # ----------------------------------------

        with right:

            st.markdown(
                "### Source ERP"
            )

            source_mode = st.radio(
                "Source Type",
                [
                    "ERP API Entity",
                    "SQL Server Table"
                ],
                horizontal=True
            )

            source_table = None
            source_field = None

            if source_mode == "ERP API Entity":

                if st.button("Refresh ERP Tables"):
                    st.session_state.pop("erp_table_names", None)

                erp_tables = load_erp_tables()
                table_search = st.text_input(
                    "Search ERP Tables",
                    placeholder="Type part of a table name",
                    key="erp_table_search"
                ).strip().casefold()
                filtered_tables = [
                    name for name in erp_tables
                    if table_search in name.casefold()
                ]
                st.caption(f"{len(filtered_tables)} of {len(erp_tables)} ERP tables")

                if filtered_tables:
                    source_table = st.selectbox(
                        "ERP Source Table",
                        filtered_tables,
                        key="erp_selected_table"
                    )
                    source_fields = load_erp_columns(source_table)
                    source_field = st.selectbox(
                        "ERP Source Field",
                        source_fields,
                        key=f"erp_source_field_{source_table}"
                    ) if source_fields else None

                    if not source_fields:
                        st.warning(f"No columns returned for {source_table}.")
                elif erp_tables:
                    st.info("No ERP tables match your search.")
                else:
                    st.warning("No ERP tables available from the API.")

            else:

                source_options = [
                    table_identifier(row)
                    for row in tables
                ]

                selected_source = st.selectbox(
                    "Source Table",
                    source_options,
                    key="source_table"
                )

                source_schema, source_name = (
                    selected_source.split(".", 1)
                )

                source_table = selected_source

                source_columns = load_columns(
                    source_name,
                    source_schema
                )

                source_fields = [
                    col["COLUMN_NAME"]
                    for col in source_columns
                ]

                source_field = st.selectbox(
                    "Source Field",
                    source_fields,
                    key="source_field"
                ) if source_fields else None

        # ----------------------------------------
        # MAPPING PREVIEW
        # ----------------------------------------

        st.divider()

        st.markdown(
            "### Mapping Preview"
        )

        preview_left, preview_mid, preview_right = (
            st.columns([5, 1, 5])
        )

        with preview_left:

            st.info(
                f"{source_table or '-'}"
                f".{source_field or '-'}"
            )

        with preview_mid:
            st.markdown("### →")

        with preview_right:

            st.success(
                f"{standard_selected}"
                f".{standard_field or '-'}"
            )

        # ----------------------------------------
        # SAVE MAPPING
        # ----------------------------------------

        save_message = st.session_state.pop("mapping_save_success", None)
        if save_message:
            st.success(save_message)

        if st.button(
            "Save Mapping",
            type="primary",
            use_container_width=True
        ):

            if not all([
                standard_table,
                standard_field,
                source_table,
                source_field
            ]):

                st.warning(
                    "Please select all fields."
                )


            else:

                payload = {
                    "standard_table": (standard_table if standard_schema == "dbo" else standard_selected),
                    "standard_table_field": (
                        standard_field
                    ),
                    "source_table": source_table,
                    "source_field": source_field
                }

                result = call_api(
                    "POST",
                    "/mappings",
                    payload
                )

                if result:

                    st.session_state["mapping_save_success"] = result.get(
                        "message", "Mapping saved successfully."
                    )
                    st.rerun()


# ================================================
# TAB 3 - SAVED MAPPINGS
# ================================================

with tab3:

    st.subheader("Saved ERP Field Mappings")

    update_message = st.session_state.pop("mapping_update_success", None)
    if update_message:
        st.success(update_message)

    if st.button("Refresh Mappings"):
        st.rerun()

    if not mappings:

        st.info(
            "No field mappings have been saved."
        )

    else:

        st.metric(
            "Total Mappings",
            len(mappings)
        )

        for mapping in mappings:

            mapping_id = mapping["MappingId"]

            source_text = (
                f"{mapping['SourceTable']}."
                f"{mapping['SourceField']}"
            )

            standard_text = (
                f"{mapping['StandardTable']}."
                f"{mapping['StandardTableField']}"
            )

            with st.expander(
                f"Mapping #{mapping_id}: "
                f"{source_text} → {standard_text}"
            ):

                edit_left, edit_right = st.columns(2)
                with edit_left:
                    st.markdown("**Source ERP**")
                    updated_source_table = st.text_input(
                        "Source Table", value=mapping["SourceTable"],
                        key=f"edit_source_table_{mapping_id}", max_chars=150
                    )
                    updated_source_field = st.text_input(
                        "Source Field", value=mapping["SourceField"],
                        key=f"edit_source_field_{mapping_id}", max_chars=150
                    )
                with edit_right:
                    st.markdown("**Standard Database**")
                    updated_standard_table = st.text_input(
                        "Standard Table", value=mapping["StandardTable"],
                        key=f"edit_standard_table_{mapping_id}", max_chars=150,
                        help="Include the schema for non-dbo tables, for example dev.Core_SupplierAccounts."
                    )
                    updated_standard_field = st.text_input(
                        "Standard Field", value=mapping["StandardTableField"],
                        key=f"edit_standard_field_{mapping_id}", max_chars=150
                    )

                update_payload = {
                    "standard_table": updated_standard_table.strip(),
                    "standard_table_field": updated_standard_field.strip(),
                    "source_table": updated_source_table.strip(),
                    "source_field": updated_source_field.strip(),
                }
                original_payload = {
                    "standard_table": mapping["StandardTable"],
                    "standard_table_field": mapping["StandardTableField"],
                    "source_table": mapping["SourceTable"],
                    "source_field": mapping["SourceField"],
                }
                changed = update_payload != original_payload
                complete = all(update_payload.values())

                st.markdown("#### Mapping Preview")
                preview_source, preview_target = st.columns(2)
                preview_source.info(
                    f"{update_payload['source_table'] or '-'}."
                    f"{update_payload['source_field'] or '-'}"
                )
                preview_target.success(
                    f"{update_payload['standard_table'] or '-'}."
                    f"{update_payload['standard_table_field'] or '-'}"
                )
                st.dataframe([
                    {"Setting": label, "Saved value": original_payload[key],
                     "New value": update_payload[key]}
                    for key, label in (
                        ("source_table", "Source Table"),
                        ("source_field", "Source Field"),
                        ("standard_table", "Standard Table"),
                        ("standard_table_field", "Standard Field"),
                    )
                ], use_container_width=True, hide_index=True)
                with st.expander("Mapping JSON Preview"):
                    st.json(update_payload)

                if not complete:
                    st.warning("All mapping fields are required.")
                elif changed:
                    st.caption("Unsaved changes. Review the preview, then update the mapping.")
                else:
                    st.caption("Edit a field above to update this mapping.")

                if st.button(
                    "Update Mapping", key=f"update_mapping_{mapping_id}",
                    type="primary", disabled=not (complete and changed)
                ):
                    result = call_api("PUT", f"/mappings/{mapping_id}", update_payload)
                    if result:
                        st.session_state["mapping_update_success"] = result.get(
                            "message", "Mapping updated successfully."
                        )
                        st.rerun()

                st.divider()

                st.write(
                    "Created:",
                    mapping.get("Created", "-")
                )

                st.write(
                    "Updated:",
                    mapping.get("Updated", "-")
                )

                if st.button(
                    "Delete Mapping",
                    key=f"delete_{mapping_id}"
                ):

                    result = call_api(
                        "DELETE",
                        f"/mappings/{mapping_id}"
                    )

                    if result:

                        st.success(
                            result["message"]
                        )

                        st.rerun()
