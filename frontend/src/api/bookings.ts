import service from '@/utils/request'

export interface BookingInfo {
  color: string
  user_name: string
}

export async function getBookings(
  instrument: string,
  date: string,
): Promise<Record<number, BookingInfo>> {
  const response = await service.get('/api/booking/all', { params: { instrument, date } })
  return response.data.bookings || {}
}

export async function submitBookings(
  instrument: string,
  submitData: { date: string; slots: number[] },
) {
  const thisDate = submitData.date
  const slots = submitData.slots

  if (!thisDate || slots.length === 0) {
    alert('请先选择日期和时间段')
    return
  }

  try {
    const targetData = {
      instrument: instrument,
      date: thisDate,
      slots: slots,
    }

    console.log('发送的数据:', targetData)

    // 使用 axios.post，第二个参数直接传对象
    await service.post('/api/booking/save', targetData)
  } catch (error) {
    return false
  }
}

export async function cancelBookings(
  instrument: string,
  cancelData: { date: string; slots: number[] },
) {
  const thisDate = cancelData.date
  const slots = cancelData.slots

  try {
    const token = localStorage.getItem('access_token')
    if (!token) {
      return false
    }
    const targetData = {
      instrument: instrument,
      date: thisDate,
      slots: slots,
    }
    await service.post('/api/booking/cancel', targetData)
  } catch (error) {
    return false
  }
}
