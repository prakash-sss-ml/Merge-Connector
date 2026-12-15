from fastapi import FastAPI

from app.routers.table_router import router as table_router
from app.routers.mapping_router import router as mapping_router
from app.routers.d365_router import router as d365_router
from app.routers.integration_router import router as integration_router


app = FastAPI(
    title="ERP Field Mapping API",
    version="1.0.0"
)


app.include_router(table_router)
app.include_router(mapping_router)
app.include_router(d365_router)
app.include_router(integration_router)

@app.get("/")
def root():

    return {
        "message": "ERP Field Mapping API running"
    }