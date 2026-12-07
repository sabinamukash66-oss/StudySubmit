from fastapi import APIRouter

from app.routers.assignments import create, listing, partial_update, read, remove, update

router = APIRouter(prefix="/items", tags=["items"])
router.add_api_route("", listing, methods=["GET"])
router.add_api_route("", create, methods=["POST"], status_code=201)
router.add_api_route("/{identifier}", read, methods=["GET"])
router.add_api_route("/{identifier}", update, methods=["PUT"])
router.add_api_route("/{identifier}", partial_update, methods=["PATCH"])
router.add_api_route("/{identifier}", remove, methods=["DELETE"], status_code=204)
