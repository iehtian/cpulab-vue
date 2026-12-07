"""Flask 应用入口：组装配置、扩展与各业务路由蓝图。"""

import os
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from log_config import logger
from routes import (
    auth,
    bookings,
    daily_plan,
    duty_log,
    dygx,
    misc,
    oauth,
    reagent_usage,
    reagents,
    spaces,
    zones,
)

CORS_ORIGINS = [
    "http://localhost:5501",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://localhost:5173",
    "https://127.0.0.1:5173",
]

# 以 /api 为前缀注册的业务蓝图
API_BLUEPRINTS = (
    auth,
    bookings,
    daily_plan,
    duty_log,
    dygx,
    misc,
    oauth,
    reagent_usage,
    reagents,
    spaces,
    zones,
)


def _load_env_file():
    """将仓库根目录 .env 载入 os.environ（仅服务端使用，已被 .gitignore 忽略）。"""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def create_app():
    _load_env_file()
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app, supports_credentials=True, origins=CORS_ORIGINS)

    @app.after_request
    def add_cache_headers(response):
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
            response.headers["Vary"] = "Authorization, Origin"
        return response

    JWTManager(app)

    for module in API_BLUEPRINTS:
        app.register_blueprint(module.bp, url_prefix="/api")

    @app.get("/healthz")
    def healthz():
        """健康检查接口"""
        logger.info("健康检查接口被访问")
        return jsonify({"status": "ok"})

    return app


app = create_app()


if __name__ == "__main__":
    import database as db

    if db.initialize_database():
        logger.info("数据库初始化完成（users/bookings/date_plans），系统已准备好运行")
    else:
        logger.error("数据库初始化失败，请检查错误日志")
    app.run(host="0.0.0.0", port=5001, debug=True)
