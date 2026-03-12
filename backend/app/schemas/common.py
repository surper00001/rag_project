"""通用模型：错误体、分页等，与前端 ApiError 对齐。"""
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """统一错误响应结构。"""
    code: str
    message: str
    details: dict | list | None = None
