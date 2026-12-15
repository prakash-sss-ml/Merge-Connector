from pydantic import BaseModel, Field


class ColumnRequest(BaseModel):
    table_name: str = Field(min_length=1, max_length=128)
    schema_name: str = Field(default="dev", min_length=1, max_length=128)
