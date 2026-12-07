# AUTO-GENERATED from shared/reagent_event_types.json - DO NOT EDIT.
# Regenerate: python scripts/gen_event_types.py

EVENT_USE = 1  # 取用
EVENT_SET = 2  # 设置总量,如创建新瓶或补货
EVENT_REMOVE = 3  # 移除已用完
EVENT_ADD = 4  # 增加新入库

EVENT_TEXT = {
    EVENT_USE: "使用",
    EVENT_SET: "设置",
    EVENT_REMOVE: "移除空瓶",
    EVENT_ADD: "添加新瓶",
}
