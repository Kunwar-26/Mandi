from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.integrations import router as integrations_router
from app.api.v1.invoices import router as invoices_router
from app.api.v1.outlets import router as outlets_router
from app.api.v1.phase2 import router as phase2_router
from app.api.v1.phase3 import router as phase3_router
from app.api.v1.purchase_orders import router as po_router
from app.api.v1.telephony import router as telephony_router
from app.api.v1.vendors import router as vendors_router
from app.api.v1.voice import router as voice_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(invoices_router)
api_router.include_router(vendors_router)
api_router.include_router(po_router)
api_router.include_router(phase2_router)
api_router.include_router(phase3_router)
api_router.include_router(integrations_router)
api_router.include_router(voice_router)
api_router.include_router(telephony_router)
api_router.include_router(outlets_router)
