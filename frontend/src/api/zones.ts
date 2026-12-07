import service from '@/utils/request'

export interface Zone {
  id: number
  name: string
  parentId: number | null
  sortOrder: number | null
  children?: Zone[]
}

/** 后端返回 snake_case 字段，在 api 层统一转换为 camelCase */
interface ZoneDto {
  id: number
  name: string
  parent_id: number | null
  space_id: number
  sort_order: number | null
  children?: ZoneDto[]
}

function toZone(dto: ZoneDto): Zone {
  return {
    id: dto.id,
    name: dto.name,
    parentId: dto.parent_id,
    sortOrder: dto.sort_order,
    children: dto.children?.map(toZone),
  }
}

export async function getZonesBySpace(spaceId: number): Promise<Zone[]> {
  const response = await service.get(`/api/zone/all/${spaceId}`)
  return (response.data.zones || []).map(toZone)
}

export async function addZone(
  parentId: number | null,
  spaceId: number,
  name: string,
): Promise<void> {
  await service.post('/api/zone/add', { parent_id: parentId, space_id: spaceId, name })
}

export async function deleteZoneById(id: number): Promise<void> {
  await service.delete(`/api/zone/delete/${id}`)
}
