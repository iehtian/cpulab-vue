import io

from flask import Blueprint, jsonify, request, send_file
from flask_jwt_extended import jwt_required
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

import database as db
from constants.event_type import EVENT_SET, EVENT_TEXT
from log_config import logger
from utils.helpers import fail

bp = Blueprint("reagent_usage", __name__)


@bp.route("/reagent/usage/add", methods=["POST"])
@jwt_required()
def add_reagent_usage():
    """添加试剂使用记录"""
    try:
        data = request.get_json()
        reagent_id = data.get("reagent_id")
        user_id = data.get("user_id")
        amount = data.get("amount")

        if not reagent_id or not user_id:
            return fail("缺少试剂或用户信息，请刷新后重试")

        db.add_reagent_usage(reagent_id, user_id, amount=amount)
        logger.info(
            f"Reagent usage record added for reagent_id={reagent_id}, "
            f"user_id={user_id}, amount={amount}."
        )
        return jsonify({"message": "使用记录已添加"})
    except ValueError as e:
        logger.warning(f"添加试剂使用记录失败: {e}")
        return fail(str(e), 400)
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error adding reagent usage record: {e}")
        return fail("添加使用记录失败", 500)


@bp.route("/reagent/usage/remove_bottle", methods=["POST"])
@jwt_required()
def remove_empty_bottle():
    """移除已用完的1瓶，瓶数减1"""
    try:
        data = request.get_json()
        reagent_id = data.get("reagent_id")
        user_id = data.get("user_id")

        if not reagent_id or not user_id:
            return fail("缺少试剂或用户信息，请刷新后重试")

        db.remove_empty_bottle(reagent_id, user_id)
        logger.info(f"Empty bottle removed for reagent_id={reagent_id}, user_id={user_id}.")
        return jsonify({"message": "已移除一瓶用完的试剂"})
    except ValueError as e:
        logger.warning(f"移除已用完的整瓶失败: {e}")
        return fail(str(e), 400)
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error removing empty bottle: {e}")
        return fail("移除已用完的整瓶失败", 500)


@bp.route("/reagent/usage/add_bottle", methods=["POST"])
@jwt_required()
def add_new_bottle():
    """新增1瓶，瓶数与余量各增加一瓶"""
    try:
        data = request.get_json()
        reagent_id = data.get("reagent_id")
        user_id = data.get("user_id")

        if not reagent_id or not user_id:
            return fail("缺少试剂或用户信息，请刷新后重试")

        db.add_new_bottle(reagent_id, user_id)
        logger.info(f"New bottle added for reagent_id={reagent_id}, user_id={user_id}.")
        return jsonify({"message": "已新增一瓶试剂"})
    except ValueError as e:
        logger.warning(f"新增整瓶失败: {e}")
        return fail(str(e), 400)
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error adding new bottle: {e}")
        return fail("新增整瓶失败", 500)


@bp.route("/reagent/usage/last", methods=["GET"])
def get_last_reagent_use():
    """获取指定试剂最新一条取用记录"""
    try:
        reagent_id = request.args.get("reagent_id", type=int)
        if not reagent_id:
            return fail("缺少试剂信息，请刷新后重试")

        last_use = db.get_last_reagent_use(reagent_id)
        logger.info(f"Retrieved last reagent use for reagent_id={reagent_id}.")
        return jsonify({"last_use": last_use})
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error retrieving last reagent use: {e}")
        return fail("获取最后取用失败", 500)


@bp.route("/reagent/usage/edit", methods=["POST"])
@jwt_required()
def edit_reagent_usage():
    """修改本人最后一次取用的用量"""
    try:
        data = request.get_json()
        usage_id = data.get("usage_id")
        user_id = data.get("user_id")
        amount = data.get("amount")

        if not usage_id or not user_id:
            return fail("缺少取用记录或用户信息，请刷新后重试")

        db.edit_last_reagent_usage(usage_id, user_id, amount)
        logger.info(f"Reagent usage edited: usage_id={usage_id}, user_id={user_id}.")
        return jsonify({"message": "用量已修改"})
    except ValueError as e:
        logger.warning(f"修改试剂用量失败: {e}")
        return fail(str(e), 400)
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error editing reagent usage: {e}")
        return fail("修改用量失败", 500)


@bp.route("/reagent/usage/revoke", methods=["POST"])
@jwt_required()
def revoke_reagent_usage():
    """撤销本人最后一次取用"""
    try:
        data = request.get_json()
        usage_id = data.get("usage_id")
        user_id = data.get("user_id")

        if not usage_id or not user_id:
            return fail("缺少取用记录或用户信息，请刷新后重试")

        db.revoke_last_reagent_usage(usage_id, user_id)
        logger.info(f"Reagent usage revoked: usage_id={usage_id}, user_id={user_id}.")
        return jsonify({"message": "取用已撤销"})
    except ValueError as e:
        logger.warning(f"撤销试剂取用失败: {e}")
        return fail(str(e), 400)
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error revoking reagent usage: {e}")
        return fail("撤销取用失败", 500)


@bp.route("/reagent/usage/range", methods=["GET"])
def get_reagent_usage_range():
    """获取指定时间范围内的试剂使用记录"""
    try:
        reagent_id = request.args.get("reagent_id", type=int)
        start_time = request.args.get("start_time")
        end_time = request.args.get("end_time")
        if not reagent_id or not start_time or not end_time:
            return fail("缺少必要参数，请刷新后重试")

        usage_range = db.get_reagent_usage_range(reagent_id, start_time, end_time)
        logger.info(f"Retrieved reagent usage range for reagent_id={reagent_id}.")
        return jsonify({"usage_range": usage_range})
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error retrieving reagent usage range: {e}")
        return fail("获取使用记录范围失败", 500)


@bp.route("/reagent/usage/event_use_times", methods=["GET"])
def get_event_use_times():
    """获取试剂使用记录列表"""
    try:
        reagent_id = request.args.get("reagent_id", type=int)
        if not reagent_id:
            return fail("缺少试剂信息，请刷新后重试")
        times = db.get_event_use_times(reagent_id)
        logger.info(f"Retrieved EVENT_USE times for reagent_id={reagent_id}.")
        return jsonify({"times": times})
    except Exception as e:  # noqa: BLE001
        logger.exception(f"Error retrieving EVENT_USE times: {e}")
        return fail("获取使用记录列表失败", 500)


@bp.route("/reagent/usage/output", methods=["POST"])
def output_reagent_usage():
    data = request.get_json()
    reagent_id = data.get("reagent_id")
    start_time = data.get("start_time")
    end_time = data.get("end_time")
    unit = data.get("unit")
    reagent_type = data.get("reagent_type", 1)  # 默认为1，表示普通试剂
    if not reagent_id or not start_time or not end_time:
        return fail("缺少必要参数，请刷新后重试")
    usage_range = db.get_reagent_usage_range(reagent_id, start_time, end_time)
    recards = usage_range.get("records", [])
    wb = Workbook()
    ws = wb.active
    ws.title = "使用记录"

    headers = [
        "使用人",
        "使用时间",
    ]
    if reagent_type != 3:
        headers += [f"使用量({unit})", f"剩余量({unit})", "操作"]

    ws.append(headers)
    for record in recards:
        therecord = []
        therecord.append(record["user_name"])
        therecord.append(record["usage_time"])

        if reagent_type != 3:
            if record["event_type"] == EVENT_SET:
                therecord.append("-")
            else:
                therecord.append(record["amount"])
            therecord.append(record["remaining_after"])
            therecord.append(EVENT_TEXT.get(record["event_type"], "未知"))
        ws.append(therecord)

    col_widths = [14, 22, 14, 14, 10]  # 使用人 / 使用时间 / 使用量 / 剩余量 / 操作
    for i, w in enumerate(col_widths[: len(headers)], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    return send_file(
        bio,
        as_attachment=True,
        download_name=f"reagent_{reagent_id}_{start_time}_{end_time}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
