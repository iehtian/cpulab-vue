import service from '@/utils/request'

export async function getDutyLog(instrumentId: string, weekStart: string): Promise<string[]> {
  const response = await service.get('/api/duty_log/get_duty', {
    params: {
      instrument_id: instrumentId,
      week_start: weekStart,
    },
  })
  return response.data || []
}

export type RosterMember = {
  userName: string
  joinDate: string
  lastServed: string | null
}

/** 后端返回 snake_case 字段，在 api 层统一转换为 camelCase */
interface RosterMemberDto {
  user_name: string
  join_date: string
  last_served: string | null
}

export async function getDutyRoster(
  instrumentId: string,
  weekStart: string,
): Promise<RosterMember[]> {
  const response = await service.get('/api/duty_log/get_duty_roster', {
    params: {
      instrument_id: instrumentId,
      week_start: weekStart,
    },
  })
  return (response.data || []).map((dto: RosterMemberDto) => ({
    userName: dto.user_name,
    joinDate: dto.join_date,
    lastServed: dto.last_served,
  }))
}
