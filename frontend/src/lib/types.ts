export type Id = string

export interface Page<T> {
  count: number
  page: number
  total_pages: number
  results: T[]
}

export interface Person {
  id: Id
  full_name: string
  /** Null once the person has deleted their account. */
  handle: string | null
  avatar: string | null
  college: string
  department: string
}

export type Role = 'STUDENT' | 'COLLEGE_ADMIN' | 'COMPANY' | 'PLATFORM_ADMIN'

export interface Me extends Person {
  email: string
  role: Role
  email_verified: boolean
  onboarded: boolean
  college_verified: boolean
}

export interface Named {
  id: Id
  name: string
}

export interface Institution extends Named {
  short_name: string
  city: string
  state: string
}

export interface Skill extends Named {
  category: string
}

export type Level = 1 | 2 | 3 | 4
export type SkillKind = 'OFFERED' | 'WANTED'
export type TrustLabel = 'SELF_REPORTED' | 'PEER_ENDORSED' | 'ASSESSMENT_VERIFIED' | 'EVIDENCE_BACKED'

export interface StudentSkill {
  id: Id
  skill: Skill
  kind: SkillKind
  proficiency: Level
  description: string
  evidence_url: string
  labels: TrustLabel[]
  endorsement_count: number
  evidence_count: number
}

export interface MySkill extends StudentSkill {
  can_assess: boolean
}

export type Goal = 'LEARN' | 'TEACH' | 'BUILD' | 'HACKATHON' | 'PORTFOLIO' | 'INTERNSHIP'
export type Mode = 'ONLINE' | 'IN_PERSON' | 'FLEXIBLE'
export type Commitment = 'LIGHT' | 'REGULAR' | 'INTENSIVE'

export interface Slot {
  weekday: number
  start_time: string
  end_time: string
}

export interface Profile {
  id: Id
  handle: string
  full_name: string
  avatar: string | null
  bio: string
  institution: Institution | null
  department: Named | null
  academic_year: number | null
  college_email: string
  college_verified_at: string | null
  interests: Named[]
  github_url: string
  linkedin_url: string
  website_url: string
  goals: Goal[]
  collaboration_mode: Mode | ''
  commitment: Commitment | ''
  is_discoverable: boolean
  email_notifications: boolean
  onboarding_completed_at: string | null
  availability: Slot[]
  completion: { percent: number; steps: { key: string; label: string; done: boolean }[] }
}

export interface MatchScore {
  total: number
  skill: number
  goal: number
  availability: number
  preference: number
  is_reciprocal: boolean
  reasons: { component: 'skill' | 'goal' | 'availability' | 'preference'; text: string }[]
}

export interface StudentCard {
  id: Id
  handle: string
  user: Person
  academic_year: number | null
  bio: string
  skills_offered: StudentSkill[]
  skills_wanted: StudentSkill[]
  college_verified: boolean
  has_portfolio: boolean
  reputation_score: number
  match: MatchScore | null
}

export interface StudentDetail extends StudentCard {
  interests: Named[]
  goals: Goal[]
  collaboration_mode: Mode | ''
  commitment: Commitment | ''
  github_url: string
  linkedin_url: string
  website_url: string
  relationship: {
    status: 'NONE' | 'SENT' | 'RECEIVED' | 'CONNECTED'
    request_id: Id | null
    can_message: boolean
  }
}

export type SectionKey = 'recommended' | 'partners' | 'experts' | 'teammates' | 'recently_active'
export type Sections = Record<SectionKey, StudentCard[]>

export type RequestStatus = 'PENDING' | 'ACCEPTED' | 'REJECTED' | 'CANCELLED'

export interface CollaborationRequest {
  id: Id
  sender: Person
  recipient: Person
  kind: 'LEARN' | 'SWAP' | 'TEAM_UP'
  skill: Named | null
  offered_skill: Named | null
  message: string
  status: RequestStatus
  created_at: string
  responded_at: string | null
}

export type ProjectStatus = 'RECRUITING' | 'IN_PROGRESS' | 'COMPLETED' | 'ARCHIVED'
export type ProjectCategory =
  | 'WEB' | 'MOBILE' | 'AI_ML' | 'DATA' | 'HARDWARE' | 'DESIGN' | 'RESEARCH' | 'HACKATHON' | 'SOCIAL' | 'OTHER'

export interface ProjectCard {
  id: Id
  title: string
  description: string
  category: ProjectCategory
  status: ProjectStatus
  team_size: number
  member_count: number
  deadline: string | null
  lead: Person
  required_skills: { skill: Named; min_proficiency: Level }[]
  milestone_count: number
  milestones_done: number
  created_at: string
}

export interface ProjectMember {
  id: Id
  user: Person
  role: string
  is_lead: boolean
  created_at: string
}

export interface Invitation {
  id: Id
  project: { id: Id; title: string }
  user: Person
  kind: 'INVITE' | 'JOIN_REQUEST'
  status: RequestStatus
  role: string
  message: string
  created_at: string
}

export interface ProjectDetail extends ProjectCard {
  repository_url: string
  demo_url: string
  completed_at: string | null
  members: ProjectMember[]
  missing_skill_ids: Id[]
  is_member: boolean
  is_lead: boolean
  is_hidden: boolean
  my_invitation: Invitation | null
}

export type MilestoneStatus = 'TODO' | 'IN_PROGRESS' | 'DONE'

export interface Milestone {
  id: Id
  title: string
  description: string
  assignee: Person | null
  due_date: string | null
  status: MilestoneStatus
  completed_at: string | null
}

export interface Contribution {
  id: Id
  author: Person
  title: string
  description: string
  url: string
  skills: Named[]
  confirmed_by: Person | null
  confirmed_at: string | null
  created_at: string
}

export interface Opportunity {
  id: Id
  company: Named & { website: string; description: string }
  title: string
  description: string
  kind: 'INTERNSHIP' | 'PROJECT' | 'CHALLENGE'
  mode: Mode
  location: string
  skills: Named[]
  apply_url: string
  closes_on: string
  is_published: boolean
}

export interface OpportunityMatch {
  type: 'project' | 'opportunity'
  match: MatchScore
  project: ProjectCard | null
  opportunity: Opportunity | null
}

export interface Message {
  id: Id
  conversation: Id
  sender: Id
  body: string
  is_removed: boolean
  created_at: string
}

export interface Conversation {
  id: Id
  other: Person | null
  other_last_read_at: string | null
  last_message: Message | null
  unread: number
  last_message_at: string | null
}

export type SessionStatus = 'PROPOSED' | 'ACCEPTED' | 'REJECTED' | 'CANCELLED' | 'COMPLETED'

export interface LearningSession {
  id: Id
  organizer: Person
  partner: Person
  skill: Named
  topic: string
  agenda: string
  starts_at: string
  ends_at: string
  mode: 'ONLINE' | 'IN_PERSON'
  meeting_url: string
  location: string
  status: SessionStatus
  completed_at: string | null
  teaching: 'ME' | 'THEM' | 'BOTH'
  needs_my_response: boolean
  confirmed_by_me: boolean
  confirmed_by_other: boolean
}

export interface Reputation {
  score: number
  components: {
    key: string
    label: string
    points: number
    max_points: number
    count: number
    explanation: string
  }[]
}

export interface Review {
  id: Id
  reviewer: Person
  reliability: number
  communication: number
  skill_quality: number
  average: number
  comment: string
  context: string
  created_at: string
}

export interface PendingReview {
  person: Person
  session_id: Id | null
  project_id: Id | null
  title: string
  completed_at: string
  skills: Named[]
}

export type Visibility = 'PUBLIC' | 'STUDENTS' | 'PRIVATE'

export interface PortfolioSettings {
  headline: string
  visibility: Visibility
  show_feedback: boolean
  show_sessions: boolean
  show_reputation: boolean
}

export interface Repository extends Named {
  url: string
  description: string
}

export type AchievementStatus = 'SELF_REPORTED' | 'PENDING' | 'VERIFIED' | 'REJECTED'

export interface Achievement {
  id: Id
  title: string
  issuer: string
  achieved_on: string
  proof_url: string
  status: AchievementStatus
  decision_note?: string
}

export interface Portfolio {
  handle: string
  person: Person
  academic_year: number | null
  college_verified: boolean
  bio: string
  github_url: string
  linkedin_url: string
  website_url: string
  settings: PortfolioSettings
  is_owner: boolean
  skills: StudentSkill[]
  projects: {
    id: Id
    title: string
    description: string
    category: ProjectCategory
    completed_at: string
    repository_url: string
    demo_url: string
    role: string
    team_count: number
    skills: Named[]
  }[]
  contributions: (Omit<Contribution, 'author' | 'created_at'> & { project: string })[]
  repositories: Repository[]
  achievements: Achievement[]
  sessions: { id: Id; skill: string; completed_at: string; taught: boolean }[]
  session_count: number | null
  reviews: Review[]
  reputation: Reputation | null
}

export interface Notification {
  id: Id
  kind: string
  title: string
  body: string
  link: string
  read_at: string | null
  created_at: string
}

export interface Assessment {
  skill: Named
  expires_at: string
  pass_percent: number
  questions: { id: Id; prompt: string; options: string[] }[]
}

// --- Administration ---------------------------------------------------------
export interface AdminPerson extends Person {
  email: string
  is_active: boolean
}

export interface AdminUser extends AdminPerson {
  role: Role
  email_verified_at: string | null
  last_seen_at: string | null
  created_at: string
  suspended_reason: string
  college_verified: boolean
  open_reports: number
}

export interface Report {
  id: Id
  reporter: AdminPerson
  reported_user: AdminPerson
  target_type: 'USER' | 'PROJECT' | 'MESSAGE' | 'REVIEW'
  target_id: Id
  snapshot: string
  reason: string
  details: string
  status: 'OPEN' | 'ACTIONED' | 'DISMISSED'
  resolution_note: string
  created_at: string
}

export interface Verification {
  id: Id
  person?: AdminPerson
  institution: string
  note: string
  status: 'PENDING' | 'APPROVED' | 'REJECTED'
  decision_note: string
  has_document?: boolean
  created_at: string
}

export interface MonthMetrics {
  month: string
  successful_collaborations: number
  sessions_completed: number
  projects_completed: number
  registrations: number
  active_users: number
  retention_percent: number | null
  matches_accepted: number
  acceptance_percent: number | null
  milestones_completed: number
}

export interface Dashboard {
  totals: Record<
    | 'students' | 'active_30_days' | 'new_7_days' | 'completed_collaborations' | 'active_projects'
    | 'open_reports' | 'reported_accounts' | 'pending_verifications' | 'pending_achievements',
    number
  >
  colleges: { label: string; value: number }[]
  without_college: number
  skills: { label: string; offered: number; wanted: number }[]
  metrics: {
    months: MonthMetrics[]
    profile_completion_percent: number | null
    active_teams: number
    repeat_collaboration_percent: number | null
  }
}
