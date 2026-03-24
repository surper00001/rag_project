"""
FastAPI 入口：CORS、全局异常处理、统一错误格式、路由挂载。
启动时可选初始化 DB 表与 LangSmith 环境变量。
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from scalar_fastapi import get_scalar_api_reference

from app.config import get_settings
from app.api.v1 import (
    chat as chat_router,
    rag as rag_router,
    knowledge as knowledge_router,
    auth as auth_router,
    admin as admin_router,
    me as me_router,
    hr as hr_router,
)
from app.utils.logging import configure_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期：若配置了 LangSmith 则设置环境变量供 LangChain 自动上报 trace；
    然后尝试初始化数据库表（无 DB 或未安装 pgvector 时忽略）。
    """
    settings = get_settings()
    if settings.langsmith_tracing and settings.langsmith_api_key:
        import os
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project or "default"
    try:
        from app.core.db.init_db import init_db
        await init_db()
    except Exception:
        pass  # 如无 DB 或未安装 pgvector 则忽略
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(debug=settings.debug)

    # 关闭默认 Swagger/ReDoc，改用 Scalar 文档
    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )

    # CORS：允许前端（Next.js）跨域
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        """4xx/5xx 统一错误体。"""
        code = "UNAUTHORIZED" if exc.status_code == 401 else "RATE_LIMIT" if exc.status_code == 429 else "ERROR"
        msg = exc.detail if isinstance(exc.detail, str) else str(exc.detail) if exc.detail else "Error"
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": code, "message": msg, "details": None},
        )

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """全局异常：返回统一格式 { code, message, details } 供前端使用。"""
        code = getattr(exc, "code", "ERROR")
        message = getattr(exc, "message", str(exc))
        details = getattr(exc, "details", None)
        status = getattr(exc, "status_code", 500)
        return JSONResponse(
            status_code=status,
            content={"code": code, "message": message, "details": details},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        """请求参数校验失败（422）：统一错误体，details 附带字段级错误。"""
        return JSONResponse(
            status_code=422,
            content={"code": "VALIDATION", "message": "参数校验失败", "details": exc.errors()},
        )

    app.include_router(auth_router.router, prefix="/api/v1", tags=["auth"])
    app.include_router(chat_router.router, prefix="/api/v1", tags=["chat"])
    app.include_router(rag_router.router, prefix="/api/v1", tags=["rag"])
    app.include_router(knowledge_router.router, prefix="/api/v1", tags=["knowledge"])
    app.include_router(admin_router.router, prefix="/api/v1", tags=["admin"])
    app.include_router(me_router.router, prefix="/api/v1", tags=["me"])
    app.include_router(hr_router.router, prefix="/api/v1")

    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=settings.app_name,
            version="0.1.0",
            description="AI 项目后端 API：认证、对话、RAG、知识库（多租户）、HR 业务与异步任务。",
            routes=app.routes,
        )
        schema.setdefault("components", {}).setdefault("securitySchemes", {})[
            "BearerAuth"
        ] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "请求头中携带 Access Token：Authorization: Bearer <access_token>",
        }
        # 全局声明 BearerAuth；不需要鉴权的接口不传 token 也可调用
        schema.setdefault("security", []).append({"BearerAuth": []})
        app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = custom_openapi  # type: ignore[assignment]

    @app.get("/api-docs/openapi.json", include_in_schema=False)
    def openapi_json():
        return app.openapi()

    @app.get("/api-docs/openapi.yaml", include_in_schema=False)
    def openapi_yaml():
        import yaml

        return JSONResponse(
            content=yaml.safe_dump(app.openapi(), sort_keys=False),
            media_type="application/yaml",
        )

    @app.get("/docs", include_in_schema=False)
    def scalar_docs():
        return get_scalar_api_reference(
            title=f"{settings.app_name} Docs",
            openapi_url="/api-docs/openapi.json",
            show_sidebar=True,
            hide_models=False,
            persist_auth=True,
        )

    @app.get("/health", summary="健康检查")
    def health():
        """服务存活检查，返回 ok。"""
        return {"status": "ok"}

    return app


app = create_app()
