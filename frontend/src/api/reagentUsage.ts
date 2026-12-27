import service from '@/utils/request'
import { EventType } from '@/constants/reagentUsage'

export interface ReagentUsage {
  id: number
  reagentId: number
  userName: string
  amount?: number
  remainingAfter?: number
  usageTime: string
  eventType: EventType
}
export interface ReagentUsageList {
  total: number
  records: ReagentUsage[]
}

/** 后端返回 snake_case 字段，在 api 层统一转换为 camelCase */
interface ReagentUsageDto {
  id: number
  reagent_id: number
  user_name: string
  amount?: number
  remaining_after?: number
  usage_time: string
  event_type: EventType
}

function toReagentUsage(dto: ReagentUsageDto): ReagentUsage {
  return {
    id: dto.id,
    reagentId: dto.reagent_id,
    userName: dto.user_name,
    amount: dto.amount,
    remainingAfter: dto.remaining_after,
    usageTime: dto.usage_time,
    eventType: dto.event_type,
  }
}

export async function addReagentUsage(
  reagentId: number,
  userId: number,
  amount?: number,
): Promise<void> {
  await service.post('/api/reagent/usage/add', {
    reagent_id: reagentId,
    user_id: userId,
    amount: amount,
  })
}

export interface LastReagentUse {
  id: number
  userId: number | null
  userName: string | null
  amount: number | null
  usageTime: string
}

interface LastReagentUseDto {
  id: number
  user_id: number | null
  user_name: string | null
  amount?: number | null
  usage_time: string
}

export async function getLastReagentUse(reagentId: number): Promise<LastReagentUse | null> {
  const response = await service.get('/api/reagent/usage/last', {
    params: {
      reagent_id: reagentId,
    },
  })
  const dto: LastReagentUseDto | null = response.data.last_use
  if (!dto) return null
  return {
    id: dto.id,
    userId: dto.user_id,
    userName: dto.user_name,
    amount: dto.amount ?? null,
    usageTime: dto.usage_time,
  }
}

export async function editReagentUsage(
  usageId: number,
  userId: number,
  amount: number,
): Promise<void> {
  await service.post('/api/reagent/usage/edit', {
    usage_id: usageId,
    user_id: userId,
    amount: amount,
  })
}

export async function revokeReagentUsage(usageId: number, userId: number): Promise<void> {
  await service.post('/api/reagent/usage/revoke', {
    usage_id: usageId,
    user_id: userId,
  })
}

export async function getReagentUsageByDate(
  reagentId: number,
  startTime: string,
  endTime: string,
): Promise<ReagentUsageList> {
  const response = await service.get('/api/reagent/usage/range', {
    params: {
      reagent_id: reagentId,
      start_time: startTime,
      end_time: endTime,
    },
  })
  const data = response.data.usage_range
  return {
    total: data.total ?? 0,
    records: (data.records || []).map(toReagentUsage),
  }
}

export async function outputReagentUsageToExcel(
  reagentId: number,
  startTime: string,
  endTime: string,
  unit: string,
  reagentType: number,
  reagentName: string,
): Promise<void> {
  const response = await service.post(
    '/api/reagent/usage/output',
    {
      reagent_id: reagentId,
      start_time: startTime,
      end_time: endTime,
      unit: unit,
      reagent_type: reagentType,
    },
    { responseType: 'blob', timeout: 30000 },
  )
  const blob = new Blob([response.data], {
    type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  })
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', `${reagentName}_${startTime}_${endTime}.xlsx`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

export async function getEventUseTimes(reagentId: number) {
  const response = await service.get('/api/reagent/usage/event_use_times', {
    params: {
      reagent_id: reagentId,
    },
  })
  return response.data.times
}

export async function removeEmptyBottle(reagentId: number, userId: number): Promise<void> {
  await service.post('/api/reagent/usage/remove_bottle', {
    reagent_id: reagentId,
    user_id: userId,
  })
}

export async function addNewBottle(reagentId: number, userId: number): Promise<void> {
  await service.post('/api/reagent/usage/add_bottle', {
    reagent_id: reagentId,
    user_id: userId,
  })
}
