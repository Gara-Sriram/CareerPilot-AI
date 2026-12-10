import { Activity, ArrowRight, ArrowUpRight, CalendarDays, Check, ChevronRight, Clock, FileText, Flag, Focus,
  GitBranch, ListChecks, Mic, Orbit, Sparkles, Target } from 'lucide-react'
import { CartesianGrid, Line, LineChart, PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer,
  Tooltip, XAxis, YAxis } from 'recharts'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { dateLabel, get, percent, post } from '../services/api'
import type { Dashboard as Data, Report, Run, Skill, Task } from '../types'
import { Button, Empty, ErrorNote, Loading, Panel, PanelHeading, Progress, Spinner, Tag } from '../components/ui'
import { api } from '../services/api'

export function SkillRadar({ items }: { items: Skill[] }) {
  if (!items.length) return <Empty icon={Target} title="Your skill map starts here" detail="Run an analysis to compare your evidence with role requirements." />
  const selected = [...items].sort((a, b) => Number(b.required) - Number(a.required)).slice(0, 7).map(item => ({
    ...item, short: item.skill === 'Data Structures and Algorithms' ? 'DSA' : item.skill === 'System Design' ? 'Design' : item.skill,
  }))
  if (selected.length < 3) return <div className="stack">{selected.map(item => <div key={item.skill}><div className="inline space-between"><strong>{item.skill}</strong><span>{item.value}%</span></div><Progress value={item.value} /></div>)}</div>
  return <div className="radar-area" aria-label="Radar chart comparing verified proficiency and role targets">
    <ResponsiveContainer width="100%" height={218}><RadarChart data={selected} outerRadius="67%">
      <PolarGrid stroke="var(--border-strong)" /><PolarAngleAxis dataKey="short" tick={{ fill: 'var(--muted)', fontSize: 12 }} />
      <Radar dataKey="target" name="Role target" stroke="#8d74ff" fill="#8d74ff" fillOpacity={.15} />
      <Radar dataKey="value" name="Demonstrated" stroke="#39d8b7" fill="#39d8b7" fillOpacity={.32} />
      <Tooltip contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', borderRadius: 10 }} />
    </RadarChart></ResponsiveContainer>
    <div className="chart-legend"><span><i />Role target</span><span><i />Demonstrated</span></div>
  </div>
}

function InterviewChart({ reports }: { reports: Report[] }) {
  if (!reports.length) return <Empty icon={Mic} title="No interviews completed" detail="Finish your first mock interview to see your scores here.">
    <Button asChild variant="secondary"><Link to="/interviews">Practice an interview <ArrowRight size={15} /></Link></Button></Empty>
  return <ResponsiveContainer width="100%" height={225}><LineChart data={reports.map(row => ({ ...row, date: dateLabel(row.created_at) }))}>
    <CartesianGrid stroke="var(--border)" strokeDasharray="4 4" vertical={false} /><XAxis dataKey="date" stroke="var(--muted)" tick={{ fontSize: 11 }} />
    <YAxis domain={[0, 100]} stroke="var(--muted)" tick={{ fontSize: 11 }} width={35} />
    <Tooltip contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', borderRadius: 10 }} />
    <Line type="monotone" dataKey="score" stroke="#a491ff" strokeWidth={3} dot={{ r: 5 }} />
  </LineChart></ResponsiveContainer>
}

export function TaskRow({ task, toggle, pending }: { task: Task; toggle: (task: Task) => void; pending?: boolean }) {
  return <div className={`task-row ${task.complete ? 'task-done' : ''}`}>
    <button className="task-check" onClick={() => toggle(task)} disabled={pending} aria-pressed={task.complete}
      aria-label={`${task.complete ? 'Reopen' : 'Complete'} ${task.title}`}>{task.complete && <Check size={15} />}</button>
    <div className="task-name"><strong>{task.title}</strong><small>Day {task.day} · {task.difficulty}</small></div>
    <span className="task-time"><Clock size={14} />{task.minutes} min</span>
  </div>
}

export function useTaskToggle() {
  const query = useQueryClient()
  return useMutation({
    mutationFn: (task: Task) => api.patch(`/roadmap/tasks/${task.id}`, { complete: !task.complete }),
    onSuccess: () => { void query.invalidateQueries({ queryKey: ['dashboard'] }); void query.invalidateQueries({ queryKey: ['roadmap'] }) },
  })
}

export function Dashboard() {
  const navigate = useNavigate()
  const state = useQuery({ queryKey: ['dashboard'], queryFn: () => get<Data>('/dashboard') })
  const run = useMutation({ mutationFn: () => post<Run>('/agents/run', { goal: 'prepare', duration: state.data?.roadmap?.duration || 7 }),
    onSuccess: result => navigate(`/activity?run=${result.id}`) })
  const toggle = useTaskToggle()
  if (state.isPending) return <Loading />
  if (!state.data) return <ErrorNote error={state.error} />
  const data = state.data
  const tasks = data.roadmap?.tasks || []
  const ready = data.skills?.readiness
  const metrics = [
    { icon: Target, color: 'violet', label: 'Placement readiness', value: percent(ready), detail: 'Required skill evidence', path: '/skills' },
    { icon: FileText, color: 'cyan', label: 'Resume compatibility', value: percent(data.resume_score), detail: 'Target requirement coverage', path: '/resume' },
    { icon: ListChecks, color: 'mint', label: 'Roadmap progress', value: percent(data.completion), detail: `${data.completed_tasks} of ${tasks.length} tasks complete`, path: '/roadmap' },
    { icon: Mic, color: 'amber', label: 'Latest interview', value: percent(data.interviews.at(-1)?.score), detail: data.interviews.at(-1)?.topic || 'No completed interviews', path: '/interviews' },
  ]
  const first = data.profile.name.trim().split(/\s+/)[0]
  return <div className="dashboard stack">
    <div className="dashboard-date"><span><CalendarDays size={15} />{new Intl.DateTimeFormat('en-IN', { weekday: 'long', month: 'long', day: 'numeric' }).format(new Date())}</span>
      <Link to="/settings" className="text-link">Edit career goal <ArrowUpRight size={15} /></Link></div>
    <section className="dashboard-hero"><div className="orbital" aria-hidden="true"><i /><i /><i /><div><Orbit size={46} /></div><b /><b /><b /></div>
      <div className="dashboard-hero-content"><div className="hero-kicker"><Sparkles size={15} /> PLACEMENT WORKSPACE</div>
        <h1>Welcome, {first}</h1><p>Preparing for <strong>{data.profile.role}</strong>{data.profile.deadline && <> · Deadline {dateLabel(data.profile.deadline)}</>}</p>
        <div className="inline"><Button onClick={() => run.mutate()} disabled={run.isPending}>{run.isPending ? <Spinner /> : <Sparkles size={16} />} Run preparation agents <ArrowRight size={16} /></Button>
        <Button asChild variant="ghost"><Link to="/roadmap">View roadmap <ChevronRight size={16} /></Link></Button></div>
        <ErrorNote error={run.error} />
      </div></section>
    <div className="metrics-grid">{metrics.map(({ icon: Icon, ...metric }) => <Link to={metric.path} key={metric.label} className="panel metric">
      <div className="metric-top"><div className={`metric-icon ${metric.color}`}><Icon size={19} /></div><ArrowUpRight size={15} /></div>
      <div className="metric-label">{metric.label}</div><strong>{metric.value}</strong><small>{metric.detail}</small>
    </Link>)}</div>
    <div className="dashboard-grid">
      <Panel><PanelHeading title="Preparation tasks" detail={data.roadmap ? `Your ${data.roadmap.duration}-day plan · Version ${data.roadmap.version}` : 'Build a plan for your target role'} to="/roadmap" action="Full roadmap" />
        {tasks.length ? <><div className="completion-line"><span>{data.completed_tasks} complete</span><strong>{data.completion}%</strong></div>
          <Progress value={data.completion} /><div className="task-list">{[...tasks].sort((a, b) => Number(a.complete) - Number(b.complete)).slice(0, 4)
            .map(task => <TaskRow key={task.id} task={task} toggle={item => toggle.mutate(item)} pending={toggle.isPending} />)}</div>
          <ErrorNote error={toggle.error} /></> : <Empty icon={CalendarDays} title="No tasks scheduled" detail="Run your preparation agents to create the first roadmap." />}
      </Panel>
      <Panel><PanelHeading title="Skill evidence" detail="Demonstrated proficiency vs. role targets" to="/skills" action="Explore gaps" />
        <SkillRadar items={data.skills?.items || []} /></Panel>
      <Panel><PanelHeading title="Interview performance" detail="Results from finished sessions" to="/interviews" action="Mock interviews" />
        <InterviewChart reports={data.interviews} /></Panel>
      <Panel><PanelHeading title="Agent activity" detail="Recent events from your workflows" to="/activity" action="Open activity" />
        {data.activity.length ? <div className="activity-preview">{data.activity.slice(0, 4).map(item => <div key={item.id}>
          <span className="activity-icon"><GitBranch size={16} /></span><div><strong>{item.agent}</strong><small>{item.summary}</small></div><time>{dateLabel(item.created_at, true)}</time>
        </div>)}</div> : <Empty icon={Activity} title="No agent activity yet" detail="Start a workflow to follow the agents as they work." />}</Panel>
      <Panel><PanelHeading title="Suggested roles" detail="Ranked by skill coverage" to="/jobs" action="Browse jobs" />
        <div className="job-preview">{data.jobs.map(job => <Link to="/jobs" key={job.id}><span className="activity-icon"><Focus size={17} /></span>
          <div><strong>{job.title}</strong><small>{job.company || job.source} · {job.source}</small></div><Tag tone="mint">{percent(job.match)} match</Tag></Link>)}</div>
      </Panel>
      <Panel><PanelHeading title="Next priorities" detail="Based on the latest skill assessment" to="/skills" action="See evidence" />
        {data.recommendations.length ? <ul className="priority-list">{data.recommendations.map(item => <li key={item}><Flag size={17} />{item}</li>)}</ul>
          : <Empty icon={Sparkles} title="No recommendations yet" detail="Analyze your skills to generate practice priorities." />}
        {data.profile.deadline && <p className="muted">Placement deadline · {dateLabel(data.profile.deadline)}</p>}
        {data.applications.filter(item => item.deadline).slice(0, 3).map(item => <p key={item.id} className="muted">{item.company} · {dateLabel(item.deadline!)}</p>)}
      </Panel>
    </div>
  </div>
}
