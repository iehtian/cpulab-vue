from decimal import Decimal, InvalidOperation

from constants.event_type import EVENT_ADD, EVENT_REMOVE, EVENT_SET, EVENT_USE
from database.pgsql_config import (
    REAGENT_TABLE,
    REAGENT_USAGE_TABLE,
    USER_TABLE,
    dynamic_sql,
    get_connection,
)
from log_config import logger


def create_reagent_usage_table():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            CREATE TABLE IF NOT EXISTS {REAGENT_USAGE_TABLE} (
                id SERIAL PRIMARY KEY,
                reagent_id INTEGER REFERENCES {REAGENT_TABLE}(id) ON DELETE CASCADE,
                user_id INTEGER REFERENCES {USER_TABLE}(id) ON DELETE SET NULL,
                event_type SMALLINT NOT NULL, -- 1=取用, 2=设置总量, 3=移除已用完, 4=增加新入库
                amount NUMERIC, -- 取用量或修改总量
                remaining_after NUMERIC, -- 余量
                usage_time TIMESTAMP
                    DEFAULT (CURRENT_TIMESTAMP AT TIME ZONE 'UTC' + INTERVAL '8 hours'),
                UNIQUE (reagent_id, user_id, usage_time)
            )
            """)
        )

    logger.info(f"Table '{REAGENT_USAGE_TABLE}' ensured.")


def open_reagent(reagent_id, user_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT id,capacity,bottle_count FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
            """),
            (reagent_id,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError("该试剂不存在或已被删除")
        capacity = None
        if result[1] is not None and result[2] is not None:
            capacity = result[1] * result[2]

        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            """),
            (reagent_id, user_id, EVENT_SET, 0, capacity),
        )
    logger.info(f"Reagent opened for reagent_id={reagent_id}, user_id={user_id}.")


def add_reagent_usage(reagent_id, user_id, amount=None):
    """插入试剂使用记录"""

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT id,capacity,bottle_count FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
            """),
            (reagent_id,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError("该试剂不存在或已被删除")

        cur.execute(
            dynamic_sql(f"""
            SELECT remaining_after FROM {REAGENT_USAGE_TABLE}
            WHERE reagent_id = %s
            ORDER BY usage_time DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        last_record = cur.fetchone()

        if amount is not None:
            amount = Decimal(str(amount))
            last_remainder = last_record[0] if last_record else None
            new_remainder = last_remainder - amount if last_remainder is not None else None
        else:
            new_remainder = None
        if new_remainder is not None and new_remainder < 0:
            raise ValueError("试剂余量不足，无法取用")

        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (reagent_id, user_id, usage_time) DO NOTHING
            """),
            (
                reagent_id,
                user_id,
                EVENT_USE,
                amount,
                new_remainder,
            ),
        )
    logger.info(f"Reagent usage record upserted for reagent_id={reagent_id}, user_id={user_id}.")


def get_reagent_usage(reagent_id):
    """获取指定试剂的使用记录"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT COUNT(*) OVER () AS usage_count,
                   u.user_name,
                   r.remaining_after
            FROM {REAGENT_USAGE_TABLE} r
            LEFT JOIN {USER_TABLE} u ON u.id = r.user_id AND r.event_type = {EVENT_USE}
            WHERE r.reagent_id = %s
            ORDER BY r.usage_time DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        record = cur.fetchone()

    if record is None:
        return {"usage_count": 0, "user_name": None, "remaining": None}
    return {
        "usage_count": record[0],
        "user_name": record[1],
        "remaining": record[2],
    }


def get_reagent_usage_range(reagent_id, start_time, end_time):
    """获取指定试剂的使用记录"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id,
                   u.user_name,
                   r.event_type,
                   r.amount,
                   r.remaining_after,
                   r.usage_time,
                   COUNT(*) OVER () AS total   -- 窗口函数顺带算出总数
            FROM {REAGENT_USAGE_TABLE} r
            LEFT JOIN {USER_TABLE} u ON u.id = r.user_id
            WHERE r.reagent_id = %s
              AND r.usage_time >= %s
              AND r.usage_time <= (%s::date + INTERVAL '1 day')
            ORDER BY r.usage_time DESC, r.id DESC
            """),
            (reagent_id, start_time, end_time),
        )
        rows = cur.fetchall()

    total = rows[0][6] if rows else 0
    records = [
        {
            "id": row[0],
            "user_name": row[1],
            "event_type": row[2],
            "amount": row[3],
            "remaining_after": row[4],
            "usage_time": row[5].strftime("%Y-%m-%d %H:%M:%S") if row[5] else None,
        }
        for row in rows
    ]
    return {"total": total, "records": records}


def get_event_use_times(reagent_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT COUNT(*) FROM {REAGENT_USAGE_TABLE}
            WHERE reagent_id = %s AND event_type = {EVENT_USE}
            """),
            (reagent_id,),
        )
        res = cur.fetchone()
    return res[0] if res else 0


def get_last_reagent_use(reagent_id):
    """获取指定试剂最新一条取用记录，没有取用记录时返回 None"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id, r.user_id, u.user_name, r.amount, r.usage_time
            FROM {REAGENT_USAGE_TABLE} r
            LEFT JOIN {USER_TABLE} u ON u.id = r.user_id
            WHERE r.reagent_id = %s AND r.event_type = {EVENT_USE}
            ORDER BY r.usage_time DESC, r.id DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        row = cur.fetchone()

    if row is None:
        return None
    return {
        "id": row[0],
        "user_id": row[1],
        "user_name": row[2],
        "amount": float(row[3]) if row[3] is not None else None,
        "usage_time": row[4].strftime("%Y-%m-%d %H:%M:%S") if row[4] else None,
    }


def _lock_last_use(cur, usage_id, user_id):
    """锁定试剂行并校验目标记录确为该试剂最新一条、且属于本人的取用记录。

    返回 (reagent_id, amount, remaining_after, usage_time)。
    """
    cur.execute(
        dynamic_sql(f"""
        SELECT reagent_id FROM {REAGENT_USAGE_TABLE} WHERE id = %s
        """),
        (usage_id,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("该取用记录不存在或已被删除")
    reagent_id = row[0]

    cur.execute(
        dynamic_sql(f"""
        SELECT id FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
        """),
        (reagent_id,),
    )
    if cur.fetchone() is None:
        raise ValueError("该试剂不存在或已被删除")

    cur.execute(
        dynamic_sql(f"""
        SELECT id, user_id, amount, remaining_after, usage_time
        FROM {REAGENT_USAGE_TABLE}
        WHERE reagent_id = %s AND event_type = {EVENT_USE}
        ORDER BY usage_time DESC, id DESC
        LIMIT 1
        """),
        (reagent_id,),
    )
    last = cur.fetchone()
    if last is None or last[0] != usage_id:
        raise ValueError("已有新的取用记录，无法修改")
    if last[1] != user_id:
        raise ValueError("只能修改本人的取用记录")
    return reagent_id, last[2], last[3], last[4]


def _shift_remaining_after(cur, reagent_id, usage_time, usage_id, delta):
    """把余量差值平移到目标记录之后的所有记录，遇到绝对值记录(EVENT_SET)即止"""
    if not delta:
        return

    cur.execute(
        dynamic_sql(f"""
        SELECT id, event_type, remaining_after
        FROM {REAGENT_USAGE_TABLE}
        WHERE reagent_id = %s AND (usage_time, id) > (%s, %s)
        ORDER BY usage_time, id
        """),
        (reagent_id, usage_time, usage_id),
    )
    shifted_ids = []
    for row_id, event_type, remaining in cur.fetchall():
        if event_type == EVENT_SET:
            break
        if remaining is not None:
            shifted_ids.append(row_id)
    if not shifted_ids:
        return

    cur.execute(
        dynamic_sql(f"""
        UPDATE {REAGENT_USAGE_TABLE}
        SET remaining_after = remaining_after + %s
        WHERE id = ANY(%s)
        """),
        (delta, shifted_ids),
    )


def edit_last_reagent_usage(usage_id, user_id, amount):
    """修改本人最后一次取用的用量，并同步其后记录的余量"""
    if amount is None:
        raise ValueError("缺少用量")
    try:
        new_amount = Decimal(str(amount))
    except InvalidOperation as e:
        raise ValueError("用量格式不正确") from e
    if not new_amount.is_finite() or new_amount <= 0:
        raise ValueError("用量必须大于 0")
    exponent = new_amount.as_tuple().exponent
    if isinstance(exponent, int) and exponent < -3:
        raise ValueError("用量最多保留 3 位小数")

    with get_connection() as conn, conn.cursor() as cur:
        reagent_id, old_amount, remaining_after, usage_time = _lock_last_use(
            cur, usage_id, user_id
        )
        old_amount = Decimal(str(old_amount)) if old_amount is not None else Decimal(0)
        delta = old_amount - new_amount
        new_remaining = remaining_after + delta if remaining_after is not None else None
        if new_remaining is not None and new_remaining < 0:
            raise ValueError("试剂余量不足，无法取用")

        cur.execute(
            dynamic_sql(f"""
            UPDATE {REAGENT_USAGE_TABLE}
            SET amount = %s, remaining_after = %s
            WHERE id = %s
            """),
            (new_amount, new_remaining, usage_id),
        )
        _shift_remaining_after(cur, reagent_id, usage_time, usage_id, delta)

    logger.info(
        f"Reagent usage edited: usage_id={usage_id}, reagent_id={reagent_id}, "
        f"user_id={user_id}, amount {old_amount} -> {new_amount}."
    )


def revoke_last_reagent_usage(usage_id, user_id):
    """撤销本人最后一次取用：删除该记录并把余量还原到其后记录"""
    with get_connection() as conn, conn.cursor() as cur:
        reagent_id, amount, _remaining, usage_time = _lock_last_use(cur, usage_id, user_id)
        delta = Decimal(str(amount)) if amount is not None else Decimal(0)

        cur.execute(
            dynamic_sql(f"""
            DELETE FROM {REAGENT_USAGE_TABLE} WHERE id = %s
            """),
            (usage_id,),
        )
        _shift_remaining_after(cur, reagent_id, usage_time, usage_id, delta)

    logger.info(
        f"Reagent usage revoked: usage_id={usage_id}, reagent_id={reagent_id}, "
        f"user_id={user_id}, amount={amount}."
    )


def remove_reagent_usage(reagent_id, user_id):
    """插入试剂使用记录，表示移除已用完"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT id,capacity,bottle_count FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
            """),
            (reagent_id,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError("该试剂不存在或已被删除")

        cur.execute(
            dynamic_sql(f"""
            SELECT remaining_after FROM {REAGENT_USAGE_TABLE}
            WHERE reagent_id = %s
            ORDER BY usage_time DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        last_record = cur.fetchone()
        last_remainder = last_record[0] if last_record else None

        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (reagent_id, user_id, usage_time) DO NOTHING
            """),
            (
                reagent_id,
                user_id,
                EVENT_REMOVE,
                0,
                last_remainder,
            ),
        )
    logger.info(f"Reagent removal record upserted for reagent_id={reagent_id}, user_id={user_id}.")


def remove_empty_bottle(reagent_id, user_id):
    """移除已用完的1瓶：要求瓶数>1且已消耗量>1瓶，成功后 bottle_count 减 1"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT id, capacity, bottle_count
            FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
            """),
            (reagent_id,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError("该试剂不存在或已被删除")
        capacity, bottle_count = result[1], result[2]
        if capacity is None or bottle_count is None:
            raise ValueError("该试剂未设置容量或瓶数，无法移除整瓶")
        if bottle_count <= 1:
            raise ValueError("瓶数必须大于 1 才能移除已用完的整瓶")

        cur.execute(
            dynamic_sql(f"""
            SELECT remaining_after FROM {REAGENT_USAGE_TABLE}
            WHERE reagent_id = %s
            ORDER BY usage_time DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        last_record = cur.fetchone()
        if last_record is None or last_record[0] is None:
            raise ValueError("该试剂没有余量记录，无法移除整瓶")
        last_remainder = last_record[0]

        # 已消耗量 = 总容量 - 当前余量，必须大于 1 瓶
        consumed = capacity * bottle_count - last_remainder
        if consumed <= capacity:
            raise ValueError("已消耗量不足 1 瓶，无法移除已用完的整瓶")

        cur.execute(
            dynamic_sql(f"""
            UPDATE {REAGENT_TABLE} SET bottle_count = bottle_count - 1 WHERE id = %s
            """),
            (reagent_id,),
        )
        # 移除空瓶不改变余量，仅留审计记录
        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (reagent_id, user_id, usage_time) DO NOTHING
            """),
            (reagent_id, user_id, EVENT_REMOVE, 0, last_remainder),
        )
    logger.info(f"Empty bottle removed for reagent_id={reagent_id}, user_id={user_id}.")


def add_new_bottle(reagent_id, user_id):
    """新增1瓶：bottle_count 加 1，余量增加一瓶容量"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT id, capacity, bottle_count
            FROM {REAGENT_TABLE} WHERE id = %s FOR UPDATE
            """),
            (reagent_id,),
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError("该试剂不存在或已被删除")
        capacity = result[1]
        if capacity is None:
            raise ValueError("该试剂未设置容量，无法新增整瓶")

        cur.execute(
            dynamic_sql(f"""
            SELECT remaining_after FROM {REAGENT_USAGE_TABLE}
            WHERE reagent_id = %s
            ORDER BY usage_time DESC
            LIMIT 1
            """),
            (reagent_id,),
        )
        last_record = cur.fetchone()
        if last_record is None or last_record[0] is None:
            raise ValueError("该试剂没有余量记录，无法新增整瓶")
        new_remainder = last_record[0] + capacity

        cur.execute(
            dynamic_sql(f"""
            UPDATE {REAGENT_TABLE}
            SET bottle_count = COALESCE(bottle_count, 0) + 1
            WHERE id = %s
            """),
            (reagent_id,),
        )
        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (reagent_id, user_id, usage_time) DO NOTHING
            """),
            (reagent_id, user_id, EVENT_ADD, capacity, new_remainder),
        )
    logger.info(f"New bottle added for reagent_id={reagent_id}, user_id={user_id}.")
