from psycopg.errors import UniqueViolation

from database.pgsql_config import (
    REAGENT_TABLE,
    REAGENT_USAGE_TABLE,
    SPACE_TABLE,
    ZONE_TABLE,
    dynamic_sql,
    get_connection,
)
from database.reagent_usage import EVENT_SET, EVENT_USE
from log_config import logger


def create_reagent_table():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            CREATE TABLE IF NOT EXISTS {REAGENT_TABLE} (
                id SERIAL PRIMARY KEY,
                zone_id INTEGER REFERENCES {ZONE_TABLE}(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                CAS_number TEXT,
                unit integer,
                -- 试剂类别: 1=普通试剂, 2=危化品, 3=生物试剂, 4=色谱级试剂
                category INTEGER NOT NULL,
                -- 仅色谱级试剂和危化品使用, 其余类别必须为 NULL
                capacity NUMERIC CHECK (capacity > 0),
                bottle_count INTEGER CHECK (bottle_count > 0),
                need2restock BOOLEAN DEFAULT FALSE,
                created_at TIMESTAMP
                    DEFAULT (CURRENT_TIMESTAMP AT TIME ZONE 'UTC' + INTERVAL '8 hours'),
                UNIQUE (zone_id, name),
                -- 容量和瓶数仅允许出现在色谱级试剂和危化品上
                CHECK (category = 4 OR category = 2 OR (capacity IS NULL AND bottle_count IS NULL))
            )
            """)
        )
    logger.info(f"Table '{REAGENT_TABLE}' ensured.")


_unset = object()


def upsert_reagent(
    zone_id,
    user_id,
    *,
    unit=_unset,
    name=_unset,
    category=_unset,
    cas_number=_unset,
    capacity=_unset,
    bottle_count=_unset,
    needs_restock=_unset,
):
    """插入或更新试剂信息"""
    if zone_id is None:
        raise ValueError("zone_id cannot be None")
    if user_id is None:
        raise ValueError("user_id cannot be None")
    candidate_fields = {
        "name": name,
        "category": category,
        "CAS_number": cas_number,
        "capacity": capacity,
        "unit": unit,
        "bottle_count": bottle_count,
        "need2restock": needs_restock,
    }
    update_fields = {k: v for k, v in candidate_fields.items() if v is not _unset}
    if not update_fields:
        logger.info("No fields to update for reagent.")
        return
    with get_connection() as conn, conn.cursor() as cur:
        columns = ", ".join(update_fields.keys())
        placeholders = ", ".join(["%s"] * len(update_fields))
        set_clause = ", ".join(f"{k} = EXCLUDED.{k}" for k in update_fields.keys())
        values = list(update_fields.values())
        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_TABLE} (zone_id, {columns})
            VALUES (%s, {placeholders})
            ON CONFLICT (zone_id, name) DO UPDATE SET {set_clause}
            RETURNING id, capacity, bottle_count
            """),
            [zone_id] + values,
        )
        result = cur.fetchone()
        if result is None:
            raise RuntimeError("upsert 后未能取回试剂记录")
        reagent_id = result[0]
        total_capacity = None
        if result[1] is not None and result[2] is not None:
            total_capacity = result[1] * result[2]

        # 记录创建者
        cur.execute(
            dynamic_sql(f"""
            INSERT INTO {REAGENT_USAGE_TABLE}
                (reagent_id, user_id, event_type, amount, remaining_after)
            VALUES (%s, %s, %s, %s, %s)
            """),
            (reagent_id, user_id, EVENT_SET, 0, total_capacity),
        )


def set_needs_restock(reagent_id, needs_restock):
    """更新试剂的补货状态"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            UPDATE {REAGENT_TABLE}
            SET need2restock = %s
            WHERE id = %s
            """),
            (needs_restock, reagent_id),
        )
    logger.info(f"Reagent needs_restock updated for reagent_id={reagent_id}.")


def move_reagent(reagent_id, target_zone_id):
    """把试剂移动到目标区域，保留 id 与全部取用历史；返回源区域 ID"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT zone_id, name FROM {REAGENT_TABLE}
            WHERE id = %s
            FOR UPDATE
            """),
            (reagent_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("该试剂不存在或已被删除")
        source_zone_id, name = row

        cur.execute(
            dynamic_sql(f"SELECT 1 FROM {ZONE_TABLE} WHERE id = %s"),
            (target_zone_id,),
        )
        if cur.fetchone() is None:
            raise ValueError("目标区域不存在")

        if source_zone_id == target_zone_id:
            raise ValueError("试剂已在该区域")

        cur.execute(
            dynamic_sql(f"""
            SELECT 1 FROM {REAGENT_TABLE}
            WHERE zone_id = %s AND name = %s
            """),
            (target_zone_id, name),
        )
        if cur.fetchone() is not None:
            raise ValueError("目标区域已存在同名试剂")

        try:
            cur.execute(
                dynamic_sql(f"UPDATE {REAGENT_TABLE} SET zone_id = %s WHERE id = %s"),
                (target_zone_id, reagent_id),
            )
        except UniqueViolation as e:
            # 并发下两个移动同时写入同一区域，唯一约束兜底
            raise ValueError("目标区域已存在同名试剂") from e

    logger.info(
        f"Reagent moved: reagent_id={reagent_id}, "
        f"zone {source_zone_id} -> {target_zone_id}."
    )
    return source_zone_id


def get_reagents_by_zone(zone_id):
    """根据区域 ID 获取试剂信息"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id, r.zone_id, r.name, r.CAS_number,  r.unit,r.category, r.capacity,
                r.bottle_count,  r.need2restock,
                 u.remaining_after
            FROM {REAGENT_TABLE} AS r
            LEFT JOIN LATERAL (
                  SELECT   ru.remaining_after
                FROM {REAGENT_USAGE_TABLE} ru
                WHERE ru.reagent_id = r.id
                ORDER BY ru.usage_time DESC
                LIMIT 1
            ) AS u ON TRUE
            WHERE r.zone_id = %s
            """),
            (zone_id,),
        )
        rows = cur.fetchall()
        reagents = [
            {
                "id": row[0],
                "zone_id": row[1],
                "name": row[2],
                "cas_number": row[3],
                "unit": row[4],
                "category": row[5],
                "capacity": float(row[6]) if row[6] is not None else None,
                "bottle_count": row[7],
                "needs_restock": row[8],
                "last_remainder": row[9],
            }
            for row in rows
        ]
        return reagents


def reagent_has_usage(zone_id, name):
    """检查指定试剂（按区域+名称定位）是否已有取用记录"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT EXISTS (
                SELECT 1
                FROM {REAGENT_USAGE_TABLE} ru
                JOIN {REAGENT_TABLE} r ON r.id = ru.reagent_id
                WHERE r.zone_id = %s AND r.name = %s AND ru.event_type = {EVENT_USE}
            )
            """),
            (zone_id, name),
        )
        row = cur.fetchone()
        return bool(row[0]) if row else False


def delete_reagent_by_id(reagent_id):
    """根据试剂 ID 删除试剂信息"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            DELETE FROM {REAGENT_TABLE}
            WHERE id = %s
            """),
            (reagent_id,),
        )


def get_needs_restock_reagents():
    """获取所有需要补货的试剂信息"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id, r.zone_id, r.name, r.CAS_number,  r.unit,r.category, r.capacity,
                r.bottle_count,  r.need2restock,
                u.remaining_after
            FROM {REAGENT_TABLE} AS r
            LEFT JOIN LATERAL (
                SELECT ru.remaining_after
                FROM {REAGENT_USAGE_TABLE} ru
                WHERE ru.reagent_id = r.id
                ORDER BY ru.usage_time DESC
                LIMIT 1
            ) AS u ON TRUE
            WHERE r.need2restock = TRUE
            ORDER BY r.id
            """)
        )
        rows = cur.fetchall()
        reagents = [
            {
                "id": row[0],
                "zone_id": row[1],
                "name": row[2],
                "cas_number": row[3],
                "unit": row[4],
                "category": row[5],
                "capacity": float(row[6]) if row[6] is not None else None,
                "bottle_count": row[7],
                "needs_restock": row[8],
                "last_remainder": row[9],
            }
            for row in rows
        ]
        return reagents


def get_frequently_used_reagents(user_id):
    """获取指定用户常用的试剂信息（按该用户实际取用次数降序）"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            SELECT r.id, r.zone_id, r.name, r.CAS_number, r.unit,r.category, r.capacity,
                r.bottle_count,  r.need2restock,
                t.use_count,
                u.remaining_after
            FROM (
                SELECT reagent_id, COUNT(*) AS use_count
                FROM {REAGENT_USAGE_TABLE}
                WHERE user_id = %s AND event_type = {EVENT_USE}
                GROUP BY reagent_id
            ) AS t
            JOIN {REAGENT_TABLE} AS r ON r.id = t.reagent_id
            LEFT JOIN LATERAL (
                SELECT ru.remaining_after
                FROM {REAGENT_USAGE_TABLE} ru
                WHERE ru.reagent_id = r.id AND ru.event_type = {EVENT_USE}
                ORDER BY ru.usage_time DESC
                LIMIT 1
            ) AS u ON TRUE
            ORDER BY t.use_count DESC
            """),
            (user_id,),
        )
        rows = cur.fetchall()
        reagents = [
            {
                "id": row[0],
                "zone_id": row[1],
                "name": row[2],
                "cas_number": row[3],
                "unit": row[4],
                "category": row[5],
                "capacity": float(row[6]) if row[6] is not None else None,
                "bottle_count": row[7],
                "needs_restock": row[8],
                "times": row[9],
                "last_remainder": row[10],
            }
            for row in rows
        ]
        return reagents


def get_all_reagents():
    """获取所有试剂信息"""
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            dynamic_sql(f"""
            WITH RECURSIVE zone_chain AS (
                SELECT z.id AS start_zone, z.id, z.name, z.parent_id, 1 AS lvl
                FROM {ZONE_TABLE} z
                WHERE z.id IN (SELECT zone_id FROM {REAGENT_TABLE} WHERE zone_id IS NOT NULL)
                UNION ALL
                SELECT c.start_zone, z.id, z.name, z.parent_id, c.lvl + 1
                FROM {ZONE_TABLE} z
                JOIN zone_chain c ON c.parent_id = z.id
            ),
            zone_sites AS (
                SELECT c.start_zone,
                    CASE
                        WHEN sp.name IS NULL THEN array_agg(c.name ORDER BY c.lvl DESC)
                        ELSE array_prepend(
                            sp.name, array_agg(c.name ORDER BY c.lvl DESC)
                        )
                    END AS sites
                FROM zone_chain c
                LEFT JOIN {ZONE_TABLE} z ON z.id = c.start_zone
                LEFT JOIN {SPACE_TABLE} sp ON sp.id = z.space_id
                GROUP BY c.start_zone, sp.name
            )
            SELECT r.id, r.zone_id, r.name, r.CAS_number,r.unit, r.category, r.capacity,
                r.bottle_count, r.need2restock,
                u.remaining_after, s.sites
            FROM {REAGENT_TABLE} AS r
            LEFT JOIN LATERAL (
                SELECT ru.remaining_after
                FROM {REAGENT_USAGE_TABLE} ru
                WHERE ru.reagent_id = r.id
                ORDER BY ru.usage_time DESC
                LIMIT 1
            ) AS u ON TRUE
            LEFT JOIN zone_sites s ON s.start_zone = r.zone_id
            ORDER BY r.id
            """)
        )
        rows = cur.fetchall()
        return [
            {
                "id": row[0],
                "zone_id": row[1],
                "name": row[2],
                "cas_number": row[3],
                "unit": row[4],
                "category": row[5],
                "capacity": float(row[6]) if row[6] is not None else None,
                "bottle_count": row[7],
                "needs_restock": row[8],
                "last_remainder": row[9],
                "sites": row[10] if row[10] is not None else [],
            }
            for row in rows
        ]
