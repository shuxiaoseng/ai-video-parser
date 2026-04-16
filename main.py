from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
from pathlib import Path

from app.core.config import settings
from app.core.logger import log_info, log_error
from app.api.video import router as video_router
from app.utils.file import FileUtils

# 创建FastAPI应用
app = FastAPI(
    title="AI Video Parser",
    description="智能视频解析器，自动分析视频内容并生成分镜脚本和文案",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
app.mount("/frames", StaticFiles(directory=settings.FRAME_DIR), name="frames")
# 缩略图目录会自动创建在uploads/thumbnails下，可以通过/uploads/thumbnails访问

# 注册路由
app.include_router(video_router)


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    log_info("AI Video Parser 启动中...")
    
    # 确保目录存在
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.FRAME_DIR.mkdir(parents=True, exist_ok=True)
    
    # 清理旧文件
    FileUtils.cleanup_old_files(settings.UPLOAD_DIR, hours=settings.TEMP_FILE_CLEANUP_HOURS)
    FileUtils.cleanup_old_files(settings.FRAME_DIR, hours=settings.TEMP_FILE_CLEANUP_HOURS)
    
    # 初始化AI提供商
    try:
        # 导入所有AI提供商（触发注册）
        from app.services import image_analyzer, baidu_ai_provider, tencent_ai_provider
        
        # 获取可用的AI提供商
        from app.services.image_analyzer import get_image_analyzer
        analyzer = get_image_analyzer()
        available_providers = analyzer.get_available_providers()
        
        log_info(f"可用的AI提供商: {', '.join(available_providers)}")
        
        if not available_providers:
            log_warning("没有可用的AI提供商，图像分析功能将受限")
        
    except Exception as e:
        log_error(f"初始化AI提供商失败: {str(e)}")
    
    log_info(f"上传目录: {settings.UPLOAD_DIR}")
    log_info(f"帧目录: {settings.FRAME_DIR}")
    log_info(f"服务地址: http://{settings.HOST}:{settings.PORT}")
    log_info("AI Video Parser 启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    log_info("AI Video Parser 关闭中...")
    
    # 临时禁用文件清理以进行调试
    # FileUtils.cleanup_old_files(settings.UPLOAD_DIR, hours=1)  # 清理1小时前的文件
    # FileUtils.cleanup_old_files(settings.FRAME_DIR, hours=1)
    
    log_info("AI Video Parser 已关闭")


@app.get("/")
async def root():
    """根路径 - 返回前端页面"""
    from fastapi.responses import FileResponse
    import os
    
    frontend_path = os.path.join(os.path.dirname(__file__), "static", "index.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path)
    else:
        return {
            "message": "欢迎使用 AI Video Parser",
            "version": "1.0.0",
            "docs": "/docs",
            "frontend": "前端页面未找到，请确保static/index.html存在",
            "endpoints": {
                "upload_video": "POST /api/video/upload",
                "get_result": "GET /api/video/result/{task_id}",
                "list_tasks": "GET /api/video/tasks",
                "delete_task": "DELETE /api/video/task/{task_id}"
            }
        }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "timestamp": "2024-01-01T00:00:00Z",
        "service": "ai-video-parser"
    }


if __name__ == "__main__":
    """主函数"""
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )