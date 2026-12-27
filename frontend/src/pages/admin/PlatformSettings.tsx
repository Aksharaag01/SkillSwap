import { useState } from 'react'
import type { PublicSettings } from '@/components/announcement'
import { Button } from '@/components/button'
import { QueryView } from '@/components/feedback'
import { ConfirmButton } from '@/components/overlay'
import { Textarea, Toggle } from '@/components/form'
import { Card, PageHeader } from '@/components/layout'
import { patch } from '@/lib/api'
import { useAction, useGet } from '@/lib/query'

export default function PlatformSettings() {
  const query = useGet<PublicSettings>('/admin/settings/')
  return (
    <>
      <PageHeader title="Platform settings" />
      <QueryView query={query}>{(data) => <Form settings={data} />}</QueryView>
    </>
  )
}

function Form({ settings }: { settings: PublicSettings }) {
  const [announcement, setAnnouncement] = useState(settings.announcement)
  const save = useAction((changes: Partial<PublicSettings>) => patch('/admin/settings/', changes), { refresh: ['/admin/', '/settings/public/'], success: 'Saved' })
  return (
    <div className="max-w-2xl space-y-6">
      <Card title="Registration">
        <ConfirmButton
          title="Close registration?" body="New students cannot sign up until you open it again. Existing accounts are not affected." confirmLabel="Close registration" onConfirm={() => save.mutate({ registration_open: false })}
          trigger={(ask) => <Toggle label="New students can sign up" checked={settings.registration_open} disabled={save.isPending} onChange={(on) => (on ? save.mutate({ registration_open: true }) : ask())} />}
        />
      </Card>
      <Card title="Announcement">
        <form
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault()
            save.mutate({ announcement: announcement.trim() })
          }}
        >
          <Textarea label="Text at the top of every page" optional rows={2} maxLength={300} hint="Leave it empty to show nothing." value={announcement} onChange={(e) => setAnnouncement(e.target.value)} />
          <Button type="submit" busy={save.isPending} disabled={announcement.trim() === settings.announcement}>Save</Button>
        </form>
      </Card>
    </div>
  )
}
