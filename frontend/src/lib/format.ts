import type {
  Commitment, Goal, Level, Mode, Opportunity, ProjectCategory, ProjectStatus, TrustLabel,
} from './types'

/** Availability and sessions use one zone for everyone. It matches PLATFORM_TIME_ZONE on the server. */
export const TIME_ZONE = 'Asia/Kolkata'
const OFFSET = '+05:30'

export const LEVELS: Record<Level, string> = { 1: 'Beginner', 2: 'Intermediate', 3: 'Advanced', 4: 'Expert' }
export const YEARS: Record<number, string> = {
  1: 'First year', 2: 'Second year', 3: 'Third year', 4: 'Fourth year', 5: 'Fifth year', 6: 'Postgraduate',
}
export const GOALS: Record<Goal, string> = {
  LEARN: 'Learn new skills', TEACH: 'Teach others', BUILD: 'Build projects', HACKATHON: 'Join hackathons',
  PORTFOLIO: 'Grow my portfolio', INTERNSHIP: 'Find internships',
}
export const MODES: Record<Mode, string> = { ONLINE: 'Online', IN_PERSON: 'In person', FLEXIBLE: 'Either' }
export const COMMITMENTS: Record<Commitment, string> = {
  LIGHT: '1 to 3 hours a week', REGULAR: '4 to 7 hours a week', INTENSIVE: '8 or more hours a week',
}
export const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
export const CATEGORIES: Record<ProjectCategory, string> = {
  WEB: 'Web app', MOBILE: 'Mobile app', AI_ML: 'AI and machine learning', DATA: 'Data and analytics',
  HARDWARE: 'Hardware and IoT', DESIGN: 'Design', RESEARCH: 'Research', HACKATHON: 'Hackathon',
  SOCIAL: 'Social impact', OTHER: 'Other',
}
export const PROJECT_STATUSES: Record<ProjectStatus, string> = {
  RECRUITING: 'Looking for teammates', IN_PROGRESS: 'In progress', COMPLETED: 'Completed', ARCHIVED: 'Archived',
}
export const OPPORTUNITY_KINDS: Record<Opportunity['kind'], string> = {
  INTERNSHIP: 'Internship', PROJECT: 'Project', CHALLENGE: 'Challenge',
}
export const TRUST: Record<TrustLabel, { name: string; meaning: string }> = {
  SELF_REPORTED: { name: 'Self-reported', meaning: 'Added by the student. Nobody has checked it yet.' },
  PEER_ENDORSED: { name: 'Peer-endorsed', meaning: 'Endorsed by someone who worked with this student on SkillSwap.' },
  ASSESSMENT_VERIFIED: { name: 'Assessment-verified', meaning: 'Passed a timed SkillSwap assessment.' },
  EVIDENCE_BACKED: { name: 'Evidence-backed', meaning: 'Used in a completed project, in work a teammate confirmed.' },
}

const formatter = (options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat('en-IN', { timeZone: TIME_ZONE, ...options })
const DAY = formatter({ day: 'numeric', month: 'short', year: 'numeric' })
const DAY_NAME = formatter({ weekday: 'short', day: 'numeric', month: 'short' })
const TIME = formatter({ hour: 'numeric', minute: '2-digit', hour12: true })
const ISO_DAY = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE })

export const formatDate = (iso: string) => DAY.format(new Date(iso))
export const formatDay = (iso: string) => DAY_NAME.format(new Date(iso))
export const formatTime = (iso: string) => TIME.format(new Date(iso))
/** The calendar day in the platform time zone, as YYYY-MM-DD. */
export const dayKey = (date: Date | string) => ISO_DAY.format(new Date(date))
export const formatRange = (start: string, end: string) =>
  `${formatDay(start)}, ${formatTime(start)} to ${formatTime(end)}`

/** Turn a date input and a time input into an ISO time. */
export const toIso = (day: string, time: string) => new Date(`${day}T${time}:00${OFFSET}`).toISOString()
export const timeInputValue = (iso: string) =>
  new Intl.DateTimeFormat('en-GB', { timeZone: TIME_ZONE, hour: '2-digit', minute: '2-digit' }).format(new Date(iso))

export function timeAgo(iso: string, now = Date.now()): string {
  const minutes = Math.round((now - new Date(iso).getTime()) / 60_000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  const days = Math.round(hours / 24)
  return days < 7 ? `${days} ${days === 1 ? 'day' : 'days'} ago` : formatDate(iso)
}

export const plural = (count: number, one: string, many = `${one}s`) => `${count} ${count === 1 ? one : many}`
export const slotTime = (time: string) => {
  const [hours, minutes] = time.split(':').map(Number)
  return `${hours % 12 || 12}${minutes ? `:${String(minutes).padStart(2, '0')}` : ''} ${hours < 12 ? 'am' : 'pm'}`
}
/** "SESSION_BURST" becomes "Session burst". */
export const sentence = (code: string) => {
  const text = code.toLowerCase().replaceAll(/[_.]/g, ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}
/** Links written by people. Anything that is not a web address is dropped. */
export const safeUrl = (url: string) => (/^https?:\/\//i.test(url) ? url : undefined)
