"""数据库操作包：PostgreSQL 存储业务数据，按业务域拆分模块。"""

from .bookings import (
    delete_booking_by_id,
    delete_bookings_by_dates,
    delete_bookings_by_slots,
    get_booking_users_by_range,
    get_bookings_by_date,
    get_bookings_by_user_and_date,
    upsert_booking,
)
from .daily_plan import (
    delete_user_daily_plans,
    get_daily_plan,
    get_daily_plans_by_date,
    upsert_plan_field,
)
from .duty_log import get_duty_log, get_duty_roster
from .oauth import create_client, create_oauth_client_table, get_client
from .pgsql_client import initialize_database
from .pgsql_config import get_connection
from .reagent_usage import (
    add_new_bottle,
    add_reagent_usage,
    edit_last_reagent_usage,
    get_event_use_times,
    get_last_reagent_use,
    get_reagent_usage,
    get_reagent_usage_range,
    open_reagent,
    remove_empty_bottle,
    revoke_last_reagent_usage,
)
from .reagents import (
    delete_reagent_by_id,
    get_all_reagents,
    get_frequently_used_reagents,
    get_needs_restock_reagents,
    get_reagents_by_zone,
    move_reagent,
    reagent_has_usage,
    set_needs_restock,
    upsert_reagent,
)
from .spaces import add_space, delete_space_by_id, get_all_spaces, update_space_name
from .users import search_user_by_name, upsert_user
from .zones import add_zone, delete_zone_by_id, get_zones_by_space

__version__ = "2.0.0"

__all__ = [
    "add_new_bottle",
    "add_reagent_usage",
    "add_space",
    "add_zone",
    "create_client",
    "create_oauth_client_table",
    "delete_booking_by_id",
    "delete_bookings_by_dates",
    "delete_bookings_by_slots",
    "delete_reagent_by_id",
    "delete_space_by_id",
    "delete_user_daily_plans",
    "delete_zone_by_id",
    "edit_last_reagent_usage",
    "get_all_reagents",
    "get_all_spaces",
    "get_booking_users_by_range",
    "get_bookings_by_date",
    "get_bookings_by_user_and_date",
    "get_client",
    "get_connection",
    "get_daily_plan",
    "get_daily_plans_by_date",
    "get_duty_log",
    "get_duty_roster",
    "get_event_use_times",
    "get_frequently_used_reagents",
    "get_last_reagent_use",
    "get_needs_restock_reagents",
    "get_reagent_usage",
    "get_reagent_usage_range",
    "get_reagents_by_zone",
    "get_zones_by_space",
    "initialize_database",
    "move_reagent",
    "open_reagent",
    "reagent_has_usage",
    "remove_empty_bottle",
    "revoke_last_reagent_usage",
    "search_user_by_name",
    "set_needs_restock",
    "update_space_name",
    "upsert_booking",
    "upsert_plan_field",
    "upsert_reagent",
    "upsert_user",
]
