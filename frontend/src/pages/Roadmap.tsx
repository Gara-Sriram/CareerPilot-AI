import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { CalendarDays, GitBranch, RotateCw, Sparkles } from 'lucide-react'
import { Button, Empty, ErrorNote, Heading, Loading, Panel, PanelHeading, Progress, Tag } from '../components/ui'
import { dateLabel, get, post } from '../services/api'
import type { Duration, Roadmap as Plan, Run } from '../types'
import { TaskRow, useTaskToggle } from './Dashboard'
import { RoadmapChanges } from './RoadmapChanges'

export function Roadmap() {
  const navigate = useNavigate()
  const plan = useQuery({ queryKey: ['roadmap'], queryFn: () => get<Plan | null>('/roadmap') })
  const history = useQuery({ queryKey: ['roadmap', 'history'], queryFn: () => get<Plan[]>('/roadmap/history') })
  const [requestedDuration, setDuration] = useState<Duration>()
  const duration = requestedDuration || plan.data?.duration || 7
  const [selected, setSelected] = useState<string>()
  const [version, setVersion] = useState<string>()
  const active = version ? history.data?.find(item => item.id === version) || plan.data : plan.data
  const archived = Boolean(active && active.id !== plan.data?.id)
  const tasks = active?.tasks || []
  const task = tasks.find(item => item.id === selected) || tasks.find(item => !item.complete) || tasks[0]
  const completed = tasks.filter(item => item.complete).length
  const progress = tasks.length ? Math.round(completed / tasks.length * 100) : 0
  const toggle = useTaskToggle()
  const generate = useMutation({ mutationFn: () => post<Run>(plan.data ? '/roadmap/regenerate' : '/roadmap/generate', { duration }),
    onSuccess: run => navigate(`/activity?run=${run.id}`) })
  return <div className="stack"><Heading title="My Roadmap" description="Schedule practice and track how interview feedback changes your plan."
    actions={<div className="inline"><label className="sr-only" htmlFor="duration">Plan duration</label><select id="duration" value={duration} onChange={event => setDuration(Number(event.target.value) as Duration)}>
      {[7, 15, 30, 60, 90].map(days => <option key={days} value={days}>{days} days</option>)}</select>
      <Button onClick={() => generate.mutate()} disabled={generate.isPending}>{plan.data ? <RotateCw size={16} /> : <Sparkles size={16} />}{plan.data ? 'Regenerate plan' : 'Generate plan'}</Button></div>} />
    <ErrorNote error={plan.error || history.error || toggle.error || generate.error} />
    {plan.isPending ? <Loading /> : !active ? <Panel><Empty icon={CalendarDays} title="Your roadmap is empty" detail="Choose a duration and generate a plan." /></Panel> : <>
      <Panel><PanelHeading title={`Version ${active.version} · ${active.duration}-day plan`} detail={active.reason} />
        <div className="completion-line"><span>{completed} of {tasks.length} complete</span><strong>{progress}%</strong></div><Progress value={progress} />
        <div className="calendar-strip" aria-label="Preparation calendar">{tasks.map(item => <button key={item.id} aria-pressed={item.id === task?.id}
          className={item.complete ? 'calendar-completed' : ''} onClick={() => setSelected(item.id)}><small>{dateLabel(item.date)}</small><span>{item.day}</span></button>)}</div>
        {task ? <div className="day-detail">
          {archived ? <h3>{task.title}</h3> : <TaskRow task={task} toggle={item => toggle.mutate(item)} pending={toggle.isPending} />}
          <div className="three-columns"><div><h3>Objective</h3><p>{task.objective}</p></div><div><h3>Exercise</h3><p>{task.exercise}</p></div>
            <div><h3>Assessment</h3><p>{task.assessment}</p></div></div>
        </div> : <Empty title="No study days are available" detail="Check the placement deadline in your profile." />}
      </Panel>
      <RoadmapChanges active={active} />
      <div className="two-columns"><Panel><PanelHeading title="Weekly milestones" /><ul className="priority-list">{active.milestones.map(item =>
        <li key={item.week}><CalendarDays size={17} /><div><strong>Week {item.week}</strong><small>{item.goal}</small></div></li>)}</ul></Panel>
        <Panel><PanelHeading title="Version history" detail="Inspect what changed and why." />
          <div className="version-list">{history.data?.map(item => <button key={item.id} aria-pressed={item.id === active.id} onClick={() => { setVersion(item.id === plan.data?.id ? undefined : item.id); setSelected(undefined) }}>
            <GitBranch size={18} /><span><strong>Version {item.version}</strong><small>{item.reason}</small></span>{item.id === plan.data?.id && <Tag tone="mint">Current</Tag>}</button>)}</div>
        </Panel></div>
    </>}
  </div>
}
