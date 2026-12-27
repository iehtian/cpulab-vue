import service from '@/utils/request'
import type { ReagentCategory } from '@/constants/reagent'

export interface Reagent {
  id: number
  zoneId: number
  name: string
  casNumber: string
  unit: number
  category: ReagentCategory
  capacity: number | null
  bottleCount: number | null
  needsRestock: boolean | null
  lastRemainder: number | null
  sites: readonly string[] | null
}
export type ReagentPayload = Omit<Reagent, 'id' | 'needsRestock' | 'lastRemainder' | 'sites'>
export type ReagentTimes = Reagent & {
  times: number
}

/** 后端返回 snake_case 字段，在 api 层统一转换为 camelCase */
interface ReagentDto {
  id: number
  zone_id: number
  name: string
  cas_number: string
  unit: number
  category: ReagentCategory
  capacity: number | null
  bottle_count: number | null
  needs_restock: boolean | null
  last_remainder: number | null
  sites?: readonly string[] | null
  times?: number
}

function toReagent(dto: ReagentDto): Reagent {
  return {
    id: dto.id,
    zoneId: dto.zone_id,
    name: dto.name,
    casNumber: dto.cas_number,
    unit: dto.unit,
    category: dto.category,
    capacity: dto.capacity,
    bottleCount: dto.bottle_count,
    needsRestock: dto.needs_restock,
    lastRemainder: dto.last_remainder,
    sites: dto.sites ?? null,
  }
}

export async function getReagentsByZone(zoneId: number): Promise<Reagent[]> {
  const response = await service.get(`/api/reagent/all/${zoneId}`)
  return (response.data.reagents || []).map(toReagent)
}

export async function upsertReagent(payload: ReagentPayload, userId: number): Promise<void> {
  await service.post('/api/reagent/upsert', {
    zone_id: payload.zoneId,
    user_id: userId,
    name: payload.name,
    cas_number: payload.casNumber,
    category: payload.category,
    capacity: payload.capacity,
    bottle_count: payload.bottleCount,
    unit: payload.unit,
  })
}

export async function deleteReagentById(id: number): Promise<void> {
  await service.delete(`/api/reagent/delete/${id}`)
}

export async function moveReagent(id: number, zoneId: number, userId: number): Promise<void> {
  await service.post('/api/reagent/move', { reagent_id: id, zone_id: zoneId, user_id: userId })
}

export async function markReagentNeedsRestock(id: number, needsRestock: boolean): Promise<void> {
  await service.post('/api/reagent/mark_needs_restock', { id, needs_restock: needsRestock })
}

export async function getNeedsRestockReagents(): Promise<Reagent[]> {
  const response = await service.get('/api/reagent/get_needs_restock_reagents')
  return (response.data.reagents || []).map(toReagent)
}

export async function getFrequentlyUsedReagents(userId: number): Promise<ReagentTimes[]> {
  const response = await service.get(`/api/reagent/get_frequently_used_reagents/${userId}`)
  return (response.data.reagents || []).map((dto: ReagentDto) => ({
    ...toReagent(dto),
    times: dto.times ?? 0,
  }))
}

export async function getAllReagents(): Promise<Reagent[]> {
  const response = await service.get('/api/reagent/all')
  return (response.data.reagents || []).map(toReagent)
}
