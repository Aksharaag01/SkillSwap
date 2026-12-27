import { Share2 } from 'lucide-react'
import { useParams } from 'react-router'
import { Button, ButtonLink } from '@/components/button'
import { Empty, ErrorState, Loading } from '@/components/feedback'
import { PortfolioView } from '@/components/portfolio-view'
import { useToast } from '@/components/toast'
import { useMe } from '@/lib/auth'
import { useTitle } from '@/lib/hooks'
import { useGet } from '@/lib/query'
import type { Portfolio } from '@/lib/types'

export default function PublicPortfolio() {
  const { handle } = useParams()
  const { me } = useMe()
  const toast = useToast()
  const { data, error, refetch } = useGet<Portfolio>(`/portfolios/${handle}/`)
  useTitle(data ? `${data.person.full_name}, portfolio` : 'Portfolio')
  const share = async () => {
    try {
      await navigator.clipboard.writeText(location.href)
      toast.good('Link copied')
    } catch {
      toast.bad('Your browser did not allow copying. Copy the address from the address bar.')
    }
  }
  if (error) return <div className="container-page py-16"><ErrorState error={error} retry={() => void refetch()} /></div>
  if (!data) return <Loading />
  const isEmpty = !data.projects.length && !data.skills.length && !data.repositories.length && !data.achievements.length && !data.session_count
  return (
    <div className="container-page max-w-5xl py-12">
      {data.is_owner && data.settings.visibility !== 'PUBLIC' && (
        <p className="border-line bg-surface mb-8 rounded-lg border px-4 py-3">{data.settings.visibility === 'PRIVATE' ? 'Only you can see this page.' : 'Only logged-in students can see this page.'} You can change this in your portfolio settings.</p>
      )}
      <PortfolioView
        data={data}
        actions={
          <>
            {data.is_owner ? <ButtonLink to="/portfolio">Edit portfolio</ButtonLink> : me?.role === 'STUDENT' && me.onboarded && <ButtonLink to={`/students/${data.handle}`}>View profile</ButtonLink>}
            <Button look="secondary" icon={<Share2 className="size-4" aria-hidden />} onClick={() => void share()}>Copy link</Button>
          </>
        }
      />
      {isEmpty && <Empty title="Nothing here yet">{data.is_owner ? 'Complete a session or a project, and the result appears here by itself.' : `${data.person.full_name} has not added any work yet.`}</Empty>}
    </div>
  )
}
