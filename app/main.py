from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, grid, event, dispatch, disposal, audit, stats

app = FastAPI(
    title="社区网格事件上报与处理平台",
    description="MVP版本 - 事件上报、分派、处置、复核全流程，包含短信通知和语音备注Mock服务",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(grid.router)
app.include_router(event.router)
app.include_router(dispatch.router)
app.include_router(disposal.router)
app.include_router(audit.router)
app.include_router(stats.router)


@app.get("/")
def root():
    return {
        "message": "社区网格事件上报与处理平台 API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
