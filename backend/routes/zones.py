from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

import database as db_api
from log_config import logger
from utils.helpers import fail

bp = Blueprint("zones", __name__)


@bp.route("/zone/add", methods=["POST"])
@jwt_required()
def add_zone_api():
    """添加或更新区域信息"""
    try:
        data = request.get_json()
        parent_id = data.get("parent_id")
        space_id = data.get("space_id")
        name = data.get("name")

        if not space_id or not name:
            return fail("请填写区域名称")

        db_api.add_zone(parent_id, space_id, name)
        logger.info("区域信息已添加| 名称: {}", name)
        return jsonify({"message": "区域添加成功"})

    except Exception as e:  # noqa: BLE001
        logger.exception("区域信息添加/更新时发生异常: {}", e)
        return fail("保存区域信息失败", 500)


@bp.route("/zone/all/<int:space_id>", methods=["GET"])
def get_zone_api(space_id):
    """获取区域信息"""
    try:
        zone_info = db_api.get_zones_by_space(space_id)
        return jsonify({"zones": zone_info})
    except Exception as e:  # noqa: BLE001
        logger.exception("获取区域信息时发生异常: {}", e)
        return fail("获取区域信息失败", 500)


@bp.route("/zone/delete/<int:zone_id>", methods=["DELETE"])
@jwt_required()
def delete_zone_api(zone_id):
    """删除区域信息"""
    try:
        db_api.delete_zone_by_id(zone_id)
        logger.info("区域信息已删除| 区域ID: {}", zone_id)
        return jsonify({"message": "区域删除成功"})
    except Exception as e:  # noqa: BLE001
        logger.exception("删除区域信息时发生异常: {}", e)
        return fail("删除区域信息失败", 500)
