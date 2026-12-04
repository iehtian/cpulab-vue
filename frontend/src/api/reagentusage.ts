import service from '@/utils/request'
interface ReagentUsage {
  id: number
  reagent_id: number
  user_name: string
  amount?: number
  remaining_after?: number
  usage_time: string
  event_type: 'EVENT_USE' | 'EVENT_SET'
}
interface ReagentUsageList {
  total: number
  records: ReagentUsage[]
}
async function addReagentUsage(reagentId: number, userId: number, amount?: number): Promise<void> {
  await service.post('/api/reagent/usage/add', {
    reagent_id: reagentId,
    user_id: userId,
    amount: amount,
  })
}

async function getReagentUsageByDate(
  reagentId: number,
  startTime: string,
  endTime: string,
): Promise<ReagentUsageList> {
  const response = await service.get(`/api/reagent/usage/range`, {
    params: {
      reagent_id: reagentId,
      start_time: startTime,
      end_time: endTime,
    },
  })
  return response.data.usage_range
}

async function outputReagentUsageToExcel(
  reagentId: number,
  startTime: string,
  endTime: string,
  unit: string,
  reagentType: number,
  reagentName: string,
): Promise<void> {
  const response = await service.post(
    `/api/reagent/usage/output`,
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

async function getEventUseTimes(reagentId: number) {
  const response = await service.get(`/api/reagent/usage/EVENT_USE`, {
    params: {
      reagent_id: reagentId,
    },
  })
  return response.data.times
}

export {
  addReagentUsage,
  getReagentUsageByDate,
  outputReagentUsageToExcel,
  getEventUseTimes,
  type ReagentUsage,
  type ReagentUsageList,
}
