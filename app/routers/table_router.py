from fastapi import APIRouter
from app.schemas.table_schema import ColumnRequest

from app.services.Table_view import Tablenames
from app.services.column_view import get_columns

router = APIRouter(prefix="/tables", tags=["Tables"])


@router.get("")
def list_tables():
    return Tablenames()


@router.post("/columns")
def list_columns(request: ColumnRequest):
    return get_columns(request.table_name, request.schema_name)

