import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { Activity as Pulse, ArrowRight, CheckCircle2, CircleAlert, GitBranch, RotateCw, Sparkles, Wrench } from 'lucide-react'
import { Button, Empty, ErrorNote, Heading, Loading, Panel, PanelHeading, Tag, useToast } from '../components/ui'
import { dateLabel, get, post, terminal } from '../services/api'
import type { Activity as Event, Profile, Run } from '../types'

const statusTone = (status: string) => status === 'completed' ? 'mint' : status === 'running' || status === 'tool' ? 'cyan'
  : ['failed', 'interrupted', 'retry', 'fallback'].includes(status) ? 'amber' : 'neutral'

function EventStream({ selected }: { selected: Run }) {
  const [events, setEvents] = useState<Event[]>([])
  const [run, setRun] = useState(selected)
  const [connection, setConnection] = useState('Connecting')
  const query = useQueryClient()
  const toast = useToast()
  const notifications = query.getQueryData<Profile>(['profile'])?.notifications
  useEffect(() => {
    const client = new EventSource(`/api/agents/events/${selected.id}`, { withCredentials: true })
    client.onopen = () => setConnection('Connected')
    client.onerror = () => setConnection('Reconnecting')
    client.addEventListener('activity', message => {
      const event: Event = JSON.parse(message.data)
      setEvents(previous => previous.some(item => item.id === event.id) ? previous : [...previous, event])
      if (!terminal(selected.status)) setRun(previous => {
        const status = event.status === 'running' ? 'running' : previous.status
        return status !== previous.status ? { ...previous, status } : previous
      })
    })
    client.addEventListener('terminal', message => {
      const payload: Run = JSON.parse(message.data)
      setRun(payload)
      setConnection('Recorded')
      client.close()
      void query.invalidateQueries()
      if (!terminal(selected.status) && notifications) {
        toast(payload.status === 'completed' ? 'Preparation workflow completed.' : `Workflow ${payload.status}.`)
      }
    })
    return () => client.close()
    // The selected run ID owns the stream. Status changes from polling must not reopen it.
  }, [selected.id])
  const duration = run.finished_at ? new Date(run.finished_at).getTime() - new Date(run.created_at).getTime() : null
  return <>
    <Panel><PanelHeading title="Workflow trace" detail={`${run.goal} · ${run.mode}`} />
      <div className="inline stream-status"><Tag tone={statusTone(run.status)}>{run.status}</Tag><Tag tone="neutral">{connection}</Tag>
        {duration !== null && <span className="muted">{duration} ms total</span>}<span className="muted">{events.length} events</span></div>
      {events.length ? <ol className="event-list">{events.map(event => {
        const Icon = event.status === 'tool' ? Wrench : event.status === 'completed' ? CheckCircle2
          : ['retry', 'failed', 'fallback'].includes(event.status) ? CircleAlert : Pulse
        return <li key={event.id}><span className="activity-icon"><Icon size={17} /></span>
          <div><strong>{event.agent}</strong><p>{event.summary}</p>
            {(event.tool || event.duration_ms !== undefined) && <small>{[event.tool, event.attempt ? `Attempt ${event.attempt}` : '', event.duration_ms !== undefined ? `${event.duration_ms} ms` : ''].filter(Boolean).join(' · ')}</small>}</div>
          <div className="event-state"><Tag tone={statusTone(event.status)}>{event.status}</Tag><time>{dateLabel(event.created_at, true)}</time></div>
        </li>
      })}</ol> : <Empty title={run.status === 'interrupted' ? 'Run interrupted before the first event' : 'Waiting for workflow events'} icon={Pulse} />}
    </Panel>
    {run.checkpoint.length > 0 && <Panel><PanelHeading title="Completed checkpoints" /><div className="tokens">{run.checkpoint.map((item, index) =>
      <Tag key={`${item.step}-${index}`} tone="mint"><CheckCircle2 size={13} />{item.step}</Tag>)}</div></Panel>}
  </>
}

export function Activity() {
  const [params, setParams] = useSearchParams()
  const query = useQueryClient()
  const runs = useQuery({ queryKey: ['runs'], queryFn: () => get<Run[]>('/agents/history'),
    refetchInterval: result => result.state.data?.some(run => !terminal(run.status)) ? 1800 : 4500 })
  const runId = params.get('run')
  const selectedRun = useQuery({ queryKey: ['runs', runId], queryFn: () => get<Run>(`/agents/status/${runId}`), enabled: Boolean(runId),
    refetchInterval: result => result.state.data && !terminal(result.state.data.status) ? 1500 : false })
  const selected = runId ? selectedRun.data || runs.data?.find(run => run.id === runId) : runs.data?.[0]
  const action = useMutation({ mutationFn: (retry?: string) => retry ? post<Run>(`/agents/retry/${retry}`) : post<Run>('/agents/run'),
    onSuccess: run => { query.setQueryData(['runs', run.id], run); void query.invalidateQueries({ queryKey: ['runs'] }); setParams({ run: run.id }) } })
  return <div className="stack"><Heading title="Agent Activity" description="Follow workflow execution, tool calls, and decisions as they happen."
    actions={<Button onClick={() => action.mutate(undefined)} disabled={action.isPending || Boolean(selected && !terminal(selected.status))}><Sparkles size={16} /> Run preparation</Button>} />
    <ErrorNote error={runs.error || selectedRun.error || action.error} />
    {runs.isPending ? <Loading /> : <div className="activity-grid">
      <Panel className="run-history"><PanelHeading title="Workflow history" /><div className="version-list">
        {runs.data?.map(run => <button key={run.id} aria-pressed={selected?.id === run.id} onClick={() => setParams({ run: run.id })}>
          <GitBranch size={18} /><span><strong>{run.goal}</strong><small>{dateLabel(run.created_at)} · {dateLabel(run.created_at, true)}</small></span>
          <Tag tone={statusTone(run.status)}>{run.status}</Tag></button>)}
      </div>{!runs.data?.length && <p className="muted">Your runs will appear here.</p>}</Panel>
      <div className="stack">{selected ? <>
        {['failed', 'interrupted'].includes(selected.status) && !['question', 'answer'].includes(selected.goal) &&
          <div><Button variant="secondary" disabled={action.isPending} onClick={() => action.mutate(selected.id)}><RotateCw size={16} /> Retry workflow</Button></div>}
        <EventStream key={selected.id} selected={selected} /><div><Button asChild variant="secondary"><Link to="/roadmap">Open roadmap <ArrowRight size={16} /></Link></Button></div>
      </> : <Panel><Empty icon={Pulse} title="No workflow selected" detail="Launch a run to see agent activity." /></Panel>}</div>
    </div>}
  </div>
}
