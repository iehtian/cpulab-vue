from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required

import database as db_api
from log_config import logger
from utils.helpers import fail

bp = Blueprint("reagents", __name__)


@bp.route("/reagent/upsert", methods=["POST"])
@jwt_required()
def upsert_reagent_api():
    """添加或更新试剂信息"""
    try:
        data = request.get_json()
        zone_id = data.get("zone_id")
        user_id = data.get("user_id")
        name = data.get("name")
        cas_number = data.get("CAS_number")
        category = data.get("category")
        capacity = data.get("capacity")
        bottle_count = data.get("bottle_count")
        unit = data.get("unit")

        if not zone_id or not name or not category:
            return fail("请填写完整：所在区域、试剂名称、类别")
        if not user_id:
            return fail("缺少用户信息，请刷新后重试")

        # 已有取用记录的试剂不允许再编辑，防止历史记录的余量失去意义
        if db_api.reagent_has_usage(zone_id, name):
            return fail("该试剂已有取用记录，不能编辑")

        db_api.upsert_reagent(
            zone_id,
            user_id,
            unit=unit,
            name=name,
            cas_number=cas_number,
            category=category,
            capacity=capacity,
            bottle_count=bottle_count,
        )
        logger.info(
            "试剂信息已添加/更新| 区域ID: {}, 名称: {}, 类别: {}, "
            "容量: {}, 瓶数: {}, 用户ID: {}".format(
                zone_id,
                name,
                category,
                capacity,
                bottle_count,
                user_id,
            )
        )
        return jsonify({"message": "试剂信息已保存"})

    except Exception as e:  # noqa: BLE001
        logger.exception("试剂信息添加/更新时发生异常: {}", e)
        return fail("保存试剂信息失败", 500)


@bp.route("/reagent/all/<int:zone_id>", methods=["GET"])
def get_reagents_by_zone_api(zone_id):
    """根据区域 ID 获取试剂信息"""
    try:
        reagent_info = db_api.get_reagents_by_zone(zone_id)
        return jsonify({"reagents": reagent_info})
    except Exception as e:  # noqa: BLE001
        logger.exception("获取试剂信息时发生异常: {}", e)
        return fail("获取试剂信息失败", 500)


@bp.route("/reagent/delete/<int:reagent_id>", methods=["DELETE"])
@jwt_required()
def delete_reagent_by_id_api(reagent_id):
    """根据试剂 ID 删除试剂信息"""
    try:
        db_api.delete_reagent_by_id(reagent_id)
        logger.info("试剂信息已删除| 试剂ID: {}".format(reagent_id))
        return jsonify({"message": "试剂已删除"})
    except Exception as e:  # noqa: BLE001
        logger.exception("删除试剂信息时发生异常: {}", e)
        return fail("删除试剂失败", 500)


@bp.route("/reagent/mark_need2restock", methods=["POST"])
@jwt_required()
def mark_reagent_needs_restock_api():
    """标记试剂需要补货"""
    try:
        data = request.get_json()
        reagent_id = data.get("id")
        needs_restock = data.get("need2restock")

        if reagent_id is None or needs_restock is None:
            return fail("请提供试剂ID和补货状态")

        db_api.set_needs_restock(reagent_id, needs_restock)
        logger.info(
            "试剂补货状态已更新| 试剂ID: {}, 需要补货: {}".format(
                reagent_id,
                needs_restock,
            )
        )
        return jsonify({"message": "试剂补货状态已更新"})

    except Exception as e:  # noqa: BLE001
        logger.exception("更新试剂补货状态时发生异常: {}", e)
        return fail("更新试剂补货状态失败", 500)


@bp.route("/reagent/get_need2restock_reagents", methods=["GET"])
def get_need2restock_reagents_api():
    """获取所有需要补货的试剂"""
    try:
        reagents = db_api.get_need2restock_reagents()
        return jsonify({"reagents": reagents})
    except Exception as e:  # noqa: BLE001
        logger.exception("获取需要补货的试剂信息时发生异常: {}", e)
        return fail("获取需要补货的试剂信息失败", 500)


@bp.route("/reagent/get_common_used_reagents/<int:user_id>", methods=["GET"])
def get_frequently_used_reagents_api(user_id):
    """获取用户常用的试剂（按使用次数降序）"""
    try:
        reagents = db_api.get_frequently_used_reagents(user_id)
        return jsonify({"reagents": reagents})
    except Exception as e:  # noqa: BLE001
        logger.exception("获取用户使用次数时发生异常: {}", e)
        return fail("获取用户使用次数失败", 500)


@bp.route("/reagent/all", methods=["GET"])
def get_all_reagents_api():
    """获取所有需要补货的试剂"""
    try:
        reagents = db_api.get_all_reagents()
        return jsonify({"reagents": reagents})
    except Exception as e:  # noqa: BLE001
        logger.exception("获取所有试剂信息时发生异常: {}", e)
        return fail("获取所有试剂信息失败", 500)
