from fastapi import APIRouter

from app.routers.assignments import create, listing

router = APIRouter(prefix="/items", tags=["items"])
router.add_api_route("", listing, methods=["GET"])
router.add_api_route("", create, methods=["POST"], status_code=201)
