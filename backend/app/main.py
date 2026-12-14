from fastapi import FastAPI

from app.db import models as registered_models # noqa: F401
from app.api.routes.categories import router as categories_router
from app.api.routes.discovery import router as discovery_router
from app.api.routes.health import router as health_router
from app.api.routes.listings import router as listings_router
from app.api.routes.materials import router as materials_router
from app.api.routes.merchants import router as merchants_router
from app.api.routes.products import router as products_router
from app.core.logging import configure_logging


configure_logging()

app = FastAPI(title="Infome API", version="0.1.0")
app.include_router(health_router)
app.include_router(products_router)
app.include_router(categories_router)
app.include_router(merchants_router)
app.include_router(listings_router)
app.include_router(materials_router)
app.include_router(discovery_router)
