export const roles = ['Software Development Engineer', 'Backend Developer', 'Frontend Developer',
  'Full Stack Developer', 'Data Analyst', 'Data Scientist', 'Machine Learning Engineer',
  'DevOps Engineer', 'Cloud Engineer', 'Embedded Systems Engineer', 'Network Engineer'] as const
export type Role = typeof roles[number]
export type Duration = 7 | 15 | 30 | 60 | 90
export const stages = ['Saved', 'Applied', 'Assessment', 'Interview', 'Offer', 'Rejected'] as const
export type Stage = typeof stages[number]
export type User = { id: string; name: string; email: string; demo: boolean }
export type Profile = {
  name: string; education: string; graduation_year: number | null; skills: string[]; role: Role
  companies: string[]; hours: number; deadline: string | null; theme: 'light' | 'dark'
  notifications: boolean; learning_preference: 'balanced' | 'projects' | 'reading'
}
export type Skill = {
  skill: string; level: string; value: number; target: number; required: boolean; priority: string;
  evidence: string; hours: number; activity: string
}
export type Skills = { items: Skill[]; readiness: number | null; basis: string }
export type Job = {
  id: string; title: string; company: string; location: string; description: string; source: string; match: number | null
  required: string[]; preferred: string[]; missing: string[]; experience: string; eligibility: string; link: string
}
export type Results = {
  skills: string[]; sections: Record<string, string>; missing_sections: string[]; missing_keywords: string[]
  score: number | null; basis: string; strengths: string[]; improvements: string[]
}
export type Resume = { name: string; text: string; result: Results }
export type Task = {
  id: string; day: number; date: string; title: string; topic: string; objective: string; exercise: string
  assessment: string; minutes: number; difficulty: string; complete: boolean
}
export type Roadmap = {
  id: string; duration: Duration; version: number; reason: string; focus: string | null; tasks: Task[]
  created_at: string; milestones: { week: number; goal: string }[]
}
export type Run = {
  id: string; goal: string; status: string; mode: string; created_at: string; finished_at?: string
  checkpoint: { step: string; at: string }[]
}
export type Activity = {
  id: string; seq: number; run_id: string; agent: string; status: string; summary: string; created_at: string
  tool?: string; duration_ms?: number; attempt?: number
}
export type Answer = {
  id: string; question: string; answer: string; score: number; accuracy: number; completeness: number
  problem_solving: number; communication: number; feedback: string; misconception: string; source: string; topic: string
  concept_evidence?: { concept: string; quote: string }[]; missing_concepts?: string[]
}
export type Session = {
  id: string; kind: string; role: Role; topic: string; status: string; created_at: string; difficulty: string
  answers: Answer[]; question: { id: string; prompt: string; source: string; topic: string } | null
  roadmap_change?: string
}
export type Report = {
  id: string; created_at: string; kind: string; role: Role; topic: string; score: number; answers: Answer[]
  previous_score: number | null; roadmap_change?: string
}
export type Application = {
  id: string; company: string; title: string; stage: Stage; notes: string; deadline: string | null; link: string
}
export type Dashboard = {
  profile: Profile; demo: boolean; resume_score: number | null; skills: Skills | null; roadmap: Roadmap | null
  completed_tasks: number; completion: number; jobs: Job[]; interviews: Report[]; activity: Activity[]
  runs: Run[]; recommendations: string[]; applications: Application[]
}
