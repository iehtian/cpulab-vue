"""杂项路由：changelog 文件服务。"""

from pathlib import Path

from flask import Blueprint, send_from_directory

from log_config import logger
from utils.helpers import fail

bp = Blueprint("misc", __name__)

# 仓库根目录（backend 的上一级）
BASE_DIR = Path(__file__).resolve().parent.parent.parent


@bp.route("/changelog", methods=["GET"])
def serve_changelog_md():
    """提供 changelog.md 文件"""
    changelog_path = BASE_DIR / "changelog.md"
    if not changelog_path.exists():
        logger.warning("changelog.md 文件不存在: {}", changelog_path)
        return fail("更新日志文件不存在", 404)
    return send_from_directory(changelog_path.parent, changelog_path.name)
