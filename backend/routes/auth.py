"""认证与用户相关路由：注册、登录、认证检查、Token 刷新、个人信息、验证码。"""

import os
import time

import jwt
from flask import Blueprint, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt_identity,
    jwt_required,
)

import database as db_api
import verify_code
from log_config import logger
from utils.helpers import (
    fail,
    hash_password,
    random_color,
    set_cookie_with_defaults,
    verify_password,
)

bp = Blueprint("auth", __name__)


@bp.route("/register", methods=["POST"])
def register():
    """用户注册"""
    data = request.get_json()
    if not data:
        return fail("未收到注册信息，请重新提交")

    user_name = data.get("user_name")
    password = data.get("password")
    email = data.get("email")
    phone = data.get("phone")

    if not user_name or not password or not email:
        logger.warning(
            "注册失败 - 缺少必要字段: user_name={}, password={}, email={}",
            user_name,
            password,
            email,
        )
        return fail("请填写完整：姓名、密码、邮箱、手机号")

    if db_api.search_user_by_name(user_name):
        logger.warning("注册失败 - 用户名 [{}] 已存在", user_name)
        return fail("该姓名已被注册，请更换")

    user_color = random_color()
    hashed_password = hash_password(password)
    db_api.upsert_user(user_name, hashed_password, user_color, email, phone)

    access_token = create_access_token(
        identity=user_name, additional_claims={"color": user_color}
    )
    logger.info("新用户注册成功 | 用户名: [{}]", user_name)
    return jsonify(
        {
            "user": {"user_name": user_name, "color": user_color},
            "access_token": access_token,
        }
    )


@bp.route("/check-auth", methods=["GET"])
@jwt_required()
def check_auth():
    """检查登录状态"""
    try:
        current_user_name = get_jwt_identity()
        user = db_api.search_user_by_name(current_user_name)
        if not user:
            logger.warning("认证检查失败 - 用户 [{}] 不存在", current_user_name)
            return (
                jsonify({"logged_in": False, "message": "用户不存在，请重新登录"}),
                401,
            )

        logger.debug("用户 [{}] 认证检查通过", current_user_name)
        return jsonify(
            {"logged_in": True, "user_name": user["user_name"], "user_id": user["id"]}
        )

    except Exception as e:  # noqa: BLE001
        logger.exception("认证检查时发生异常: {}", e)
        return jsonify({"logged_in": False, "message": "登录状态无效，请重新登录"}), 401


@bp.route("/widget-sso", methods=["GET"])
@jwt_required()
def widget_sso():
    """为 Quackback 反馈组件签发短时效 ssoToken（复用本站登录态）"""
    secret = os.environ.get("QUACKBACK_SIGNING_SECRET")
    if not secret:
        logger.error("未配置 QUACKBACK_SIGNING_SECRET，无法签发反馈组件 ssoToken")
        return fail("反馈组件未配置", 500)

    user = db_api.search_user_by_name(get_jwt_identity())
    if not user or not user.get("id") or not user.get("email"):
        return fail("无法生成反馈组件身份信息", 401)

    now = int(time.time())
    claims = {
        "sub": str(user["id"]),
        "email": user["email"],
        "iat": now,
        "exp": now + 300,  # 短时效，仅供本次 identify 使用
    }
    if user.get("user_name"):
        claims["name"] = user["user_name"]

    sso_token = jwt.encode(claims, secret, algorithm="HS256")
    return jsonify({"ssoToken": sso_token})


@bp.route("/login", methods=["POST"])
def login():
    """用户登录"""
    data = request.get_json()
    user_name = data.get("user_name")
    password = data.get("password")

    if not user_name or not password:
        logger.warning("登录失败 - 请求缺少用户名或密码")
        return jsonify({"message": "姓名和密码不能为空"}), 400

    user = db_api.search_user_by_name(user_name)
    if not user:
        logger.warning("登录失败 - 用户名 [{}] 不存在", user_name)
        return jsonify({"message": "姓名或密码错误"}), 401

    if not verify_password(password, user["password"]):
        logger.warning("登录失败 - 用户 [{}] 密码错误", user_name)
        return jsonify({"message": "姓名或密码错误"}), 401

    access_token = create_access_token(
        identity=user_name,
        additional_claims={"color": user.get("color", "#FEE2E2")},
    )
    logger.info("用户 [{}] 登录成功", user_name)

    response = jsonify(
        {
            "message": "登录成功",
            "access_token": access_token,
            "user": {
                "user_name": user["user_name"],
                "user_id": user["id"],
                "color": user.get("color", "#FEE2E2"),
            },
        }
    )
    set_cookie_with_defaults(response, "user_name", user["user_name"])
    return response


@bp.route("/refresh", methods=["POST"])
@jwt_required()
def refresh():
    """刷新 JWT Token"""
    try:
        current_user_name = get_jwt_identity()
        user = db_api.search_user_by_name(current_user_name)
        if not user:
            logger.warning("Token 刷新失败 - 用户 [{}] 不存在", current_user_name)
            return jsonify({"message": "用户不存在，请重新登录"}), 401

        new_token = create_access_token(
            identity=current_user_name,
            additional_claims={"color": user.get("color", "#FEE2E2")},
        )
        logger.debug("用户 [{}] Token 刷新成功", current_user_name)
        return jsonify({"access_token": new_token})

    except Exception as e:  # noqa: BLE001
        logger.exception("刷新 Token 时发生异常: {}", e)
        return fail("登录状态刷新失败，请重新登录", 500)


@bp.route("/update_profile", methods=["POST"])
@jwt_required()
def update_profile():
    """更新当前用户的个人信息"""
    try:
        current_user_name = get_jwt_identity()
        data = request.get_json()

        user = db_api.search_user_by_name(current_user_name)
        if not user:
            logger.warning("更新信息失败 - 用户 [{}] 不存在", current_user_name)
            return fail("用户不存在", 404)

        new_password = data.get("new_password")
        new_email = data.get("new_email")
        new_phone = data.get("new_phone")
        verification_code = data.get("verify_code")

        if not verification_code:
            return fail("请输入验证码")
        if not verify_code.verify_reset_code(current_user_name, verification_code):
            logger.warning(
                "更新信息失败 - 用户 [%s] 提供的验证码无效或已过期",
                current_user_name,
            )
            return fail("验证码错误或已过期，请重新获取")

        hashed_password = (
            hash_password(new_password) if new_password else user.get("password")
        )

        db_api.upsert_user(
            current_user_name,
            hashed_password,
            user.get("color", None),
            new_email if new_email else user.get("email"),
            new_phone if new_phone else user.get("phone"),
        )

        updated_fields = []
        if new_password:
            updated_fields.append("password")
        if new_email:
            updated_fields.append("email")
        if new_phone:
            updated_fields.append("phone")

        logger.info(
            "用户 [%s] 更新个人信息成功 | 修改字段: %s",
            current_user_name,
            updated_fields,
        )
        return jsonify({"message": "资料更新成功"})

    except Exception as e:  # noqa: BLE001
        logger.exception("更新个人信息时发生异常: {}", e)
        return fail("更新个人信息失败", 500)


@bp.route("/send_reset_code", methods=["POST"])
def send_reset_code():
    """发送密码重置验证码"""
    try:
        data = request.get_json()
        user_name = data.get("user_name")
        method = data.get("method", "sms")

        if not user_name:
            return fail("请输入姓名")

        user = db_api.search_user_by_name(user_name)
        if not user:
            logger.warning("发送验证码失败 - 用户 [{}] 不存在", user_name)
            return fail("该用户不存在", 404)

        if method == "phone":
            phone = user.get("phone")
            if not phone:
                logger.warning("发送验证码失败 - 用户 [{}] 未绑定手机号", user_name)
                return fail("该用户未绑定手机号")
            verify_code.send_reset(user_name=user_name, phone=phone)
            logger.info("向用户 [{}] 手机发送重置验证码成功", user_name)

        elif method == "email":
            email = user.get("email")
            if not email:
                logger.warning("发送验证码失败 - 用户 [{}] 未绑定邮箱", user_name)
                return fail("该用户未绑定邮箱")
            verify_code.send_reset(user_name=user_name, email=email)
            logger.info("向用户 [{}] 邮箱发送重置验证码成功", user_name)

        else:
            logger.warning("发送验证码失败 - 不支持的方式: {}", method)
            return fail("不支持的找回方式，请选择手机或邮箱")

        return jsonify({"message": "验证码已发送，请注意查收"})

    except Exception as e:  # noqa: BLE001
        logger.exception("发送重置验证码时发生异常: {}", e)
        return fail("验证码发送失败", 500)


@bp.route("/reset_password", methods=["POST"])
def reset_password():
    """忘记密码 - 免登录通过验证码重置密码"""
    try:
        data = request.get_json()
        user_name = data.get("user_name")
        verification_code = data.get("verify_code")
        new_password = data.get("new_password")

        if not user_name:
            return fail("请输入姓名")
        if not verification_code:
            return fail("请输入验证码")
        if not new_password or len(new_password) < 6:
            return fail("新密码长度不能少于 6 位")

        user = db_api.search_user_by_name(user_name)
        if not user:
            logger.warning("重置密码失败 - 用户 [{}] 不存在", user_name)
            return fail("该用户不存在", 404)

        if not verify_code.verify_reset_code(user_name, verification_code):
            logger.warning(
                "重置密码失败 - 用户 [{}] 提供的验证码无效或已过期",
                user_name,
            )
            return fail("验证码错误或已过期，请重新获取")

        db_api.upsert_user(
            user_name,
            hash_password(new_password),
            user.get("color"),
            user.get("email"),
            user.get("phone"),
        )
        logger.info("用户 [{}] 通过验证码重置密码成功", user_name)
        return jsonify({"message": "密码重置成功，请使用新密码登录"})

    except Exception as e:  # noqa: BLE001
        logger.exception("重置密码时发生异常: {}", e)
        return fail("密码重置失败", 500)
