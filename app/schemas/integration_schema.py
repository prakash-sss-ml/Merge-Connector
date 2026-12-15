"""Configuration for mapping multiple D365 APIs into one standard table."""
from pydantic import BaseModel, Field


class SourceAPI(BaseModel):
    source_table: str = Field(min_length=1, max_length=150)
    entity: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$", max_length=150)
    join_fields: list[str] = Field(min_length=1)
    company: str | None = Field(default=None, min_length=1, max_length=20)


class StandardIntegrationRequest(BaseModel):
    standard_table: str = Field(min_length=1, max_length=150)
    primary_source: str = Field(min_length=1, max_length=150)
    sources: list[SourceAPI] = Field(min_length=1)