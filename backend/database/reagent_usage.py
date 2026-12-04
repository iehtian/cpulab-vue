from database.pgsql_config import (
    REAGENT_TABLE,
    REAGENT_USAGE_TABLE,
    USER_TABLE,
    dynamic_sql,
    get_connection,
)
from log_config import logger

# 使用记录的事件类型
EVENT_USE = 1  # 取用
EVENT_SET = 2  # 设置总量,如创建新瓶或补货


def create_reagent_usage_table():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            CREATE TABLE IF NOT EXISTS {REAGENT_USAGE_TABLE} (
                id SERIAL PRIMARY KEY,
                reagent_id INTEGER REFERENCES {REAGENT_TABLE}(id) ON DELETE CASCADE,
                user_id INTEGER REFERENCES {USER_TABLE}(id) ON DELETE SET NULL,
                event_type SMALLINT NOT NULL, -- 1=取用, 2=设置总量
                amount NUMERIC, -- 取用量或修改总量
                remaining_after NUMERIC, -- 余量
                usage_time TIMESTAMP DEFAULT (CURRENT_TIMESTAMP AT TIME ZONE 'UTC' + INTERVAL '8 hours'),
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
            INSERT INTO {REAGENT_USAGE_TABLE} (reagent_id, user_id, event_type, amount, remaining_after)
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
        from decimal import Decimal

        if amount is not None:
            amount = Decimal(str(amount))
            last_remainder = last_record[0] if last_record else None
            new_remainder = (
                last_remainder - amount if last_remainder is not None else None
            )
        else:
            new_remainder = None
        if new_remainder is not None and new_remainder < 0:
            raise ValueError("试剂余量不足，无法取用")

        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE} (reagent_id, user_id, event_type, amount, remaining_after)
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
    logger.info(
        f"Reagent usage record upserted for reagent_id={reagent_id}, user_id={user_id}."
    )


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
    #  开瓶贴标不应算作一次使用
    return {
        "usage_count": record[0],
        "user_name": record[1],
        "remaining": record[2],
    }


def get_reagent_usage_list(reagent_id, page=1, page_size=20):
    """分页获取指定试剂的使用记录"""
    offset = (page - 1) * page_size
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id,
                   u.user_name,
                   r.event_type,
                   r.amount,
                   r.remaining_after,
                   r.usage_time,
                   COUNT(*) OVER () AS total   -- 窗口函数顺带算出总数，和现有 get_reagent_usage 的写法一致
            FROM {REAGENT_USAGE_TABLE} r
            LEFT JOIN {USER_TABLE} u ON u.id = r.user_id
            WHERE r.reagent_id = %s
            ORDER BY r.usage_time DESC, r.id DESC   -- 加 id 二级排序，防止同一秒的记录顺序不稳定
            LIMIT %s OFFSET %s
            """),
            (reagent_id, page_size, offset),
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
            WHERE r.reagent_id = %s AND r.usage_time >= %s AND r.usage_time <= %s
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


def get_EVENT_USE_times(reagent_id):
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT COUNT(*) FROM {REAGENT_USAGE_TABLE} WHERE reagent_id = %s AND event_type = {EVENT_USE}
            """),
            (reagent_id,),
        )
        res = cur.fetchone()
    return res[0] if res else 0
