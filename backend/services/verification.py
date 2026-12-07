"""密码重置验证码：通过短信/邮件发送，Redis 存储，10 分钟内有效。"""

import json
import random

import redis
import requests
from redis.exceptions import ResponseError
from tencentcloud.common import credential
from tencentcloud.common.exception.tencent_cloud_sdk_exception import (
    TencentCloudSDKException,
)
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.ses.v20201002 import models, ses_client

from config import TENCENTCLOUD_SECRET_ID, TENCENTCLOUD_SECRET_KEY, spug_key
from log_config import logger

_redis = redis.Redis(host="localhost", port=6379, decode_responses=True)


def send_sms(phone, code):
    """通过 Spug 推送接口发送短信验证码"""
    try:
        body = {"name": "cpulab", "code": code, "targets": phone}
        requests.post(f"https://push.spug.cc/send/{spug_key}", json=body)
    except Exception as e:
        logger.error("发送短信失败: {}", e)


def send_email(email, code):
    """使用腾讯云邮件服务发送验证码"""
    try:
        # 1. 配置密钥(从环境变量读取)
        cred = credential.Credential(
            TENCENTCLOUD_SECRET_ID,
            TENCENTCLOUD_SECRET_KEY,
        )

        # 2. 配置HTTP和客户端选项
        http_profile = HttpProfile()
        http_profile.endpoint = "ses.tencentcloudapi.com"

        client_profile = ClientProfile()
        client_profile.http_profile = http_profile

        # 3. 创建SES客户端
        client = ses_client.SesClient(cred, "ap-hongkong", client_profile)

        # 4. 创建发送邮件请求
        req = models.SendEmailRequest()

        # 5. 配置邮件参数(这是关键部分)
        params = {
            "FromEmailAddress": "cpulab@cpulab.cn",  # 发件人邮箱地址(需要先在腾讯云验证)
            "Destination": [email],  # 收件人邮箱列表
            "Subject": "cpulab重置验证码",  # 邮件主题
            "Template": {  # 使用模板方式(二选一)
                "TemplateID": 160678,  # 模板ID
                "TemplateData": json.dumps(
                    {  # 模板变量
                        "code": code,
                    }
                ),
            },
        }

        req.from_json_string(json.dumps(params))

        # 6. 发送邮件
        resp = client.SendEmail(req)
        logger.debug("腾讯云邮件发送响应: {}", resp.to_json_string())
        logger.info("邮件发送成功")

    except TencentCloudSDKException as err:
        logger.error("邮件发送失败: {}", err)


def send_reset(user_name=None, phone=None, email=None):
    """发送密码重置验证码的辅助函数"""
    reset_code = f"{random.randint(100000, 999999)}"
    logger.debug("生成的重置验证码: {}", reset_code)
    if phone:
        send_sms(phone, reset_code)
    elif email:
        send_email(email, reset_code)
    else:
        logger.warning("没有提供手机号或邮箱，无法发送验证码")
        return

    # 保存到 Redis，有效期10分钟
    _redis.setex(f"reset_code:{user_name}", 600, reset_code)


def verify_reset_code(user_name, code):
    """验证用户提供的重置验证码是否正确（验证成功后一次性消费）"""
    try:
        key = f"reset_code:{user_name}"
        stored_code = _redis.get(key)
        if stored_code is None:
            return False  # 验证码不存在或已过期
        if stored_code == code:
            _redis.delete(key)
            return True
        return False
    except ResponseError as e:
        logger.error("Redis错误: {}", e)
        return False
