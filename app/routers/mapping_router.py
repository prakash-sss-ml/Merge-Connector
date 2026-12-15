from fastapi import APIRouter

from app.schemas.mapping_schema import (
    MappingCreate,
    MappingUpdate
)

from app.services.mapping_service import (
    create_mapping,
    get_all_mappings,
    update_mapping,
    delete_mapping
)


router = APIRouter(
    prefix="/mappings",
    tags=["ERP Field Mapping"]
)


@router.post("")
def create_field_mapping(payload: MappingCreate):

    return create_mapping(payload)


@router.get("")
def list_field_mappings():

    return get_all_mappings()


@router.put("/{mapping_id}")
def edit_field_mapping(
    mapping_id: int,
    payload: MappingUpdate
):

    return update_mapping(mapping_id, payload)


@router.delete("/{mapping_id}")
def remove_field_mapping(mapping_id: int):

    return delete_mapping(mapping_id)