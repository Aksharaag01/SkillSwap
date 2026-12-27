import { TokenPage } from '@/components/token-page'

export default function VerifyCollege() {
  return (
    <TokenPage
      path="/profile/college-email/confirm/"
      title="Your college is verified"
      done="A verified mark now appears next to your name."
      failed="You can send a new link from Settings."
    />
  )
}
