import { TokenPage } from '@/components/token-page'

export default function VerifyEmail() {
  return (
    <TokenPage
      path="/auth/verify-email/"
      title="Your email is confirmed"
      done="Other students can now find you, and you can send requests."
      failed="Log in and ask for a new link from the top of the page."
    />
  )
}
