// AUTO-GENERATED from shared/reagent_event_types.json - DO NOT EDIT.
// Regenerate: python scripts/gen_event_types.py

export enum EventType {
  EVENT_USE = 1,
  EVENT_SET = 2,
  EVENT_REMOVE = 3,
  EVENT_ADD = 4,
}

export type EventTagType = 'primary' | 'warning' | 'danger' | 'success'

export const EventTypeMap: Record<EventType, { text: string; type: EventTagType }> = {
  [EventType.EVENT_USE]: { text: '使用', type: 'primary' },
  [EventType.EVENT_SET]: { text: '设置', type: 'warning' },
  [EventType.EVENT_REMOVE]: { text: '移除空瓶', type: 'danger' },
  [EventType.EVENT_ADD]: { text: '添加新瓶', type: 'success' },
}
