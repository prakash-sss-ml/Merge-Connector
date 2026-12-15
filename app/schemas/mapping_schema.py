from pydantic import BaseModel, Field


class MappingCreate(BaseModel):

    standard_table: str = Field(min_length=1, max_length=150)
    standard_table_field: str = Field(min_length=1, max_length=150)

    source_table: str = Field(min_length=1, max_length=150)
    source_field: str = Field(min_length=1, max_length=150)


class MappingUpdate(MappingCreate):
    pass