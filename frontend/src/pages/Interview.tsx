import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { ArrowRight, Clock, Mic, RotateCcw, Send, Sparkles } from 'lucide-react'
import { Button, Empty, ErrorNote, Heading, Loading, Panel, PanelHeading, Progress, Spinner, Tag } from '../components/ui'
import { dateLabel, get, post } from '../services/api'
import { roles, type Answer, type Profile, type Report, type Role, type Session } from '../types'

const metrics = [
  ['accuracy', 'Technical accuracy'], ['completeness', 'Completeness'], ['problem_solving', 'Problem-solving'], ['communication', 'Communication'],
] as const

function Feedback({ answer, number }: { answer: Answer; number: number }) {
  return <details className="details" open={number === 1}>
    <summary><span>Question {number} · {answer.topic}</span><Tag tone={answer.score >= 60 ? 'mint' : 'amber'}>{answer.score}%</Tag></summary>
    <h3>{answer.question}</h3><blockquote>{answer.answer}</blockquote>
    <div className="score-grid">{metrics.map(([key, label]) => <div key={key}><div className="completion-line"><span>{label}</span><strong>{answer[key]}%</strong></div><Progress value={answer[key]} /></div>)}</div>
    <p>{answer.feedback}</p>{answer.misconception && <p>{answer.misconception}</p>}
    {answer.concept_evidence && <div>
      {answer.concept_evidence.length > 0
        ? <ul className="list-disc pl-5">{answer.concept_evidence.map(({ concept, quote }) =>
          <li key={concept}><strong>{concept}</strong> <q>{quote}</q></li>)}</ul>
        : <p>No SQL concept demonstrated.</p>}
      {answer.missing_concepts?.[0] && <p><strong>Next concept to practice</strong> {answer.missing_concepts[0]}</p>}
    </div>}
    <small className="muted">{answer.source}</small>
  </details>
}

function Timer({ start }: { start: string }) {
  const [time, setTime] = useState(Date.now)
  useEffect(() => { const tick = setInterval(() => setTime(Date.now()), 1000); return () => clearInterval(tick) }, [])
  const seconds = Math.max(0, Math.floor((time - new Date(start).getTime()) / 1000))
  return <Tag tone="neutral"><Clock size={15} />{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, '0')}</Tag>
}

export function Interviews() {
  const query = useQueryClient()
  const profile = useQuery({ queryKey: ['profile'], queryFn: () => get<Profile>('/profile') })
  const active = useQuery({ queryKey: ['interview', 'active'], queryFn: () => get<Session | null>('/interview/active') })
  const history = useQuery({ queryKey: ['interview', 'history'], queryFn: () => get<Report[]>('/interview/history') })
  const [config, setConfig] = useState<{ kind: string; difficulty: string; role?: Role; company: string }>({ kind: 'Technical', difficulty: 'Beginner', company: '' })
  const [answer, setAnswer] = useState('')
  const [report, setReport] = useState<Report | null>(null)
  const selected = active.data
  const update = (result: Session) => {
    query.setQueryData(['interview', 'active'], result)
    void query.invalidateQueries({ queryKey: ['dashboard'] })
    void query.invalidateQueries({ queryKey: ['roadmap'] })
  }
  const start = useMutation({ mutationFn: () => post<Session>('/interview/start', config), onSuccess: update })
  const submit = useMutation({
    mutationFn: ({ session, text }: { session: Session; text: string }) =>
      post<Session>('/interview/answer', { id: session.id, question_id: session.question?.id, answer: text }),
    onSuccess: result => { update(result); setAnswer('') },
  })
  const finish = useMutation({ mutationFn: (id: string) => post<Report>('/interview/finish', { id }),
    onSuccess: result => {
      query.setQueryData(['interview', 'active'], null)
      void query.invalidateQueries({ queryKey: ['interview', 'history'] })
      void query.invalidateQueries({ queryKey: ['dashboard'] })
      setReport(result)
    } })
  const working = submit.isPending || finish.isPending || start.isPending
  return <div className="stack"><Heading title="Mock Interviews" description="Practice an interview and see what the agents recommend for your next study session." />
    <ErrorNote error={active.error || history.error || start.error || submit.error || finish.error} />
    {active.isPending ? <Loading /> : report ? <Panel>
      <PanelHeading title="Performance report" detail={`${report.kind} · ${report.topic} · ${report.role}`} />
      <div className="report-score"><div className="large-stat">{report.score}%</div>
        <p className="muted">{report.previous_score === null ? 'First completed session on this topic' : `Previous interview on this topic: ${report.previous_score}%`}</p>
        <Button variant="secondary" onClick={() => setReport(null)}><RotateCcw size={16} /> Back to practice</Button></div>
      {report.roadmap_change && <div className="notice success"><Sparkles size={18} /><span>{report.roadmap_change}</span><Link className="text-link" to="/roadmap">Open roadmap <ArrowRight size={16} /></Link></div>}
      {report.answers.map((item, index) => <Feedback key={item.id} answer={item} number={index + 1} />)}
    </Panel> : selected ? <Panel>
      <div className="inline space-between"><PanelHeading title={`${selected.kind} interview`} detail={`${selected.role} · ${selected.topic}`} /><Timer start={selected.created_at} /></div>
      {selected.roadmap_change && <div className="notice success"><Sparkles size={18} /><span>{selected.roadmap_change}</span><Link className="text-link" to="/roadmap">Open roadmap <ArrowRight size={16} /></Link></div>}
      {selected.question ? <form className="stack" onSubmit={event => { event.preventDefault(); submit.mutate({ session: selected, text: answer }) }}>
        <div className="question-box"><div className="inline"><Tag>Question {selected.answers.length + 1} of 3</Tag><Tag tone="neutral">{selected.difficulty}</Tag></div>
          <h2>{selected.question.prompt}</h2><small>{selected.question.source}</small></div>
        <label>Your answer<textarea rows={6} value={answer} onChange={event => setAnswer(event.target.value)} maxLength={6000} required placeholder="Explain your reasoning and give a concrete example." /></label>
        <div className="inline"><Button disabled={!answer.trim() || working}>{submit.isPending ? <Spinner /> : <Send size={16} />} Submit answer</Button>
          {selected.answers.length > 0 && <Button type="button" variant="secondary" disabled={working} onClick={() => finish.mutate(selected.id)}>Finish and view report</Button>}</div>
      </form> : <div className="inline"><strong>All questions answered.</strong><Button disabled={working} onClick={() => finish.mutate(selected.id)}>View performance report <ArrowRight size={16} /></Button></div>}
      {selected.answers.length > 0 && <Feedback key={selected.answers.at(-1)!.id} answer={selected.answers.at(-1)!} number={selected.answers.length} />}
    </Panel> : <Panel><PanelHeading title="Start a practice session" detail="Up to three questions. Your answers guide the next question and difficulty." />
      <form className="stack" onSubmit={event => { event.preventDefault(); start.mutate() }}>
        <div className="form-grid">
          <label>Interview type<select value={config.kind} onChange={event => setConfig({ ...config, kind: event.target.value })}>
            <option>Technical</option><option>DSA</option><option>Behavioral</option><option>Role-specific</option></select></label>
          <label>Starting difficulty<select value={config.difficulty} onChange={event => setConfig({ ...config, difficulty: event.target.value })}>
            <option>Beginner</option><option>Intermediate</option><option>Advanced</option></select></label>
          <label>Target role<select value={config.role || ''} onChange={event => setConfig({ ...config, role: (event.target.value || undefined) as Role | undefined })}>
            <option value="">{profile.data?.role || 'Profile role'}</option>{roles.filter(role => role !== profile.data?.role).map(role => <option key={role}>{role}</option>)}</select></label>
          <label>Target company (optional)<input list="target-companies" value={config.company} maxLength={100} onChange={event => setConfig({ ...config, company: event.target.value })} />
            <datalist id="target-companies">{profile.data?.companies.map(company => <option key={company} value={company} />)}</datalist></label>
        </div><div><Button disabled={working}>{working ? <Spinner /> : <Mic size={17} />} Start interview</Button></div>
      </form></Panel>}
    <Panel><PanelHeading title="Interview history" detail="Compare reports from previous sessions." />
      {history.data?.length ? <div className="version-list">{history.data.map(item => <button key={item.id} onClick={() => setReport(item)} aria-pressed={report?.id === item.id}>
        <Mic size={17} /><span><strong>{item.kind} · {item.topic}</strong><small>{dateLabel(item.created_at)}</small></span><Tag>{item.score}%</Tag>
      </button>)}</div> : <Empty icon={Mic} title="No completed sessions yet" />}
    </Panel>
  </div>
}
