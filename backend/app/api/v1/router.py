from fastapi import APIRouter

from app.api.v1.routes.health import ready_router, router as health_router
from app.api.v1.routes.sources import router as sources_router
from app.api.v1.routes.data import router as data_router
from app.api.v1.routes.eda import router as eda_router
from app.api.v1.routes.plfs_historical import router as plfs_historical_router
from app.api.v1.routes.statistics import router as statistics_router
from app.api.v1.routes.hypothesis_tests import router as hypothesis_tests_router


router = APIRouter()
router.include_router(health_router)
router.include_router(ready_router)
router.include_router(sources_router)
router.include_router(data_router)
router.include_router(eda_router)
router.include_router(plfs_historical_router)
router.include_router(statistics_router)
router.include_router(hypothesis_tests_router)
