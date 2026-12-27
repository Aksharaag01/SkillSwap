import { useGet } from '@/lib/query'

export interface PublicSettings {
  registration_open: boolean
  announcement: string
}
export const usePublicSettings = () => useGet<PublicSettings>('/settings/public/', undefined, { staleTime: 300_000 })

export function Announcement() {
  const { data } = usePublicSettings()
  if (!data?.announcement) return null
  return <p className="bg-brand-soft text-brand-ink px-4 py-2 text-center text-sm font-medium">{data.announcement}</p>
}
