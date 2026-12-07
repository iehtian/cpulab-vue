from database.pgsql_config import (
    BOOKING_TABLE,
    USER_TABLE,
    dynamic_sql,
    get_connection,
)
from log_config import logger


def create_booking_table():
    with get_connection() as conn, conn.cursor() as cur:
        # 创建预约表
        cur.execute(
            dynamic_sql(f"""
            CREATE TABLE IF NOT EXISTS {BOOKING_TABLE} (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL,
                instrument_id TEXT NOT NULL,
                booking_date DATE NOT NULL,
                time_slot_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT fk_user
                    FOREIGN KEY (user_id)
                    REFERENCES {USER_TABLE}(id)
                    ON DELETE CASCADE,
                CONSTRAINT unique_time_slot
                    UNIQUE (instrument_id, booking_date, time_slot_id)
            )
            """)
        )
        # 创建索引优化查询
        cur.execute(
            dynamic_sql(
                f"CREATE INDEX IF NOT EXISTS idx_{BOOKING_TABLE}_user_id "
                f"ON {BOOKING_TABLE}(user_id)"
            )
        )
        cur.execute(
            dynamic_sql(
                f"CREATE INDEX IF NOT EXISTS idx_{BOOKING_TABLE}_date "
                f"ON {BOOKING_TABLE}(booking_date)"
            )
        )
        cur.execute(
            dynamic_sql(
                f"CREATE INDEX IF NOT EXISTS idx_{BOOKING_TABLE}_instrument_date "
                f"ON {BOOKING_TABLE}(instrument_id, booking_date)"
            )
        )
    logger.info(f"Table '{BOOKING_TABLE}' ensured.")


def upsert_booking(user_name, instrument_id, booking_date, time_slot_id):
    """插入预约，通过 user_name 获取 user_id"""
    # 先根据 user_name 查询 user_id
    get_user_sql = f"SELECT id FROM {USER_TABLE} WHERE user_name = %s"

    insert_sql = f"""
        INSERT INTO {BOOKING_TABLE}
            (user_id, instrument_id, booking_date, time_slot_id)
        VALUES (%s, %s, %s, %s)
        RETURNING id
    """
    logger.info(
        f"Creating booking -> "
        f"{{'user_name': {user_name}, 'instrument_id': {instrument_id}, "
        f"'date': {booking_date}, 'time_slot_id': {time_slot_id}}}"
    )
    with get_connection() as conn, conn.cursor() as cur:
        # 获取 user_id
        cur.execute(dynamic_sql(get_user_sql), (user_name,))
        result = cur.fetchone()

        if result is None:
            raise ValueError(f"用户 '{user_name}' 不存在")

        user_id = result[0]

        # 插入预约
        cur.execute(dynamic_sql(insert_sql), (user_id, instrument_id, booking_date, time_slot_id))
        booking_id = cur.fetchone()[0]
    logger.info(
        f"Created booking id={booking_id} -> "
        f"{{'user_name': {user_name}, 'user_id': {user_id}, "
        f"'instrument_id': {instrument_id}, 'date': {booking_date}, "
        f"'time_slot_id': {time_slot_id}}}"
    )
    return booking_id


def _row_to_booking(row):
    """将数据库行转换为预约字典

    期望行格式: (id, user_id, instrument_id, booking_date, time_slot_id, user_name)
    """

    return {
        "id": row[0],
        "user_id": row[1],
        "instrument_id": row[2],
        "date": row[3].isoformat() if row[3] else None,
        "time_slot_id": row[4] if len(row) > 4 else None,
        "user_name": row[5] if len(row) > 5 else None,
    }


def get_bookings_by_date(instrument_id, booking_date):
    """查询某仪器某日期的所有预约（关联用户信息）"""
    sql = f"""
        SELECT b.id, b.user_id, b.instrument_id, b.booking_date,
               b.time_slot_id,
               u.user_name, u.color
        FROM {BOOKING_TABLE} b
        JOIN {USER_TABLE} u ON b.user_id = u.id
        WHERE b.instrument_id = %s AND b.booking_date = %s
        ORDER BY b.time_slot_id
    """
    with get_connection() as conn, conn.cursor() as cur:
        logger.info(f"Executing SQL: {sql} with params: {(instrument_id, booking_date)}")
        cur.execute(dynamic_sql(sql), (instrument_id, booking_date))
        rows = cur.fetchall()

    # 包含用户信息的结果
    results = []
    for row in rows:
        booking = _row_to_booking(row[:6])  # 前 6 个字段（含 user_name）
        booking["color"] = row[6]  # 添加颜色信息
        results.append(booking)
    return results


def get_bookings_by_user_and_date(user_id, booking_date):
    """查询某人某日期的所有预约"""
    sql = f"""
        SELECT b.id, b.user_id, b.instrument_id, b.booking_date,
               b.time_slot_id, u.user_name
        FROM {BOOKING_TABLE} b
        JOIN {USER_TABLE} u ON b.user_id = u.id
        WHERE b.user_id = %s AND b.booking_date = %s
        ORDER BY b.time_slot_id
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(dynamic_sql(sql), (user_id, booking_date))
        rows = cur.fetchall()
        logger.info(f"Found bookings for user_id={user_id}, date={booking_date}: {rows}")
    return [_row_to_booking(row) for row in rows]


def get_booking_users_by_range(instrument_id, start_date, end_date):
    """查询某仪器在 [start_date, end_date]（含端点）内预约过的去重用户名与颜色，按用户名排序。"""
    sql = f"""
        SELECT DISTINCT u.user_name, u.color
        FROM {BOOKING_TABLE} b
        JOIN {USER_TABLE} u ON b.user_id = u.id
        WHERE b.instrument_id = %s
          AND b.booking_date BETWEEN %s AND %s
        ORDER BY u.user_name
    """
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(dynamic_sql(sql), (instrument_id, start_date, end_date))
        rows = cur.fetchall()

    logger.info(
        f"Found bookers for instrument_id={instrument_id}, range={start_date}~{end_date}: {rows}"
    )
    return [{"user_name": row[0], "color": row[1]} for row in rows]


def delete_booking_by_id(booking_id):
    """删除预约"""
    sql = f"DELETE FROM {BOOKING_TABLE} WHERE id = %s"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(dynamic_sql(sql), (booking_id,))
    logger.info(f"Deleted booking id={booking_id}")


def delete_bookings_by_dates(instrument_id, date_list):
    """删除某仪器在指定日期列表的所有预约"""
    sql = f"DELETE FROM {BOOKING_TABLE} WHERE instrument_id = %s AND booking_date = ANY(%s)"
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(dynamic_sql(sql), (instrument_id, date_list))
    logger.info(f"Deleted bookings for instrument_id={instrument_id} on dates={date_list}")


def delete_bookings_by_slots(instrument_id, date, slots):
    """删除某仪器在指定日期的指定时间段预约"""
    if not slots:
        return 0

    sql = f"""
        DELETE FROM {BOOKING_TABLE}
        WHERE instrument_id = %s
          AND booking_date = %s
          AND time_slot_id = ANY(%s)
    """

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(dynamic_sql(sql), (instrument_id, date, slots))
        deleted = cur.rowcount
    logger.info(
        f"Deleted {deleted} bookings for instrument_id={instrument_id} on date={date} slots={slots}"
    )
    return deleted
