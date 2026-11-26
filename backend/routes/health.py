from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Kiểm tra máy chủ còn sống. Công khai, chỉ trả "ok", không lộ thông tin nào khác."""
    return {"status": "ok"}
