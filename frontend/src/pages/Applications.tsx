import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ExternalLink, Pencil, Plus, Trash2 } from 'lucide-react'
import { api, dateLabel, get, post } from '../services/api'
import { stages, type Application, type Stage } from '../types'
import { Button, ErrorNote, Heading, Loading, Panel, PanelHeading, Tag, useToast } from '../components/ui'

const blank: Application = { id: '', title: '', company: '', stage: 'Saved', notes: '', deadline: null, link: '' }

export function Applications() {
  const query = useQueryClient()
  const toast = useToast()
  const data = useQuery({ queryKey: ['applications'], queryFn: () => get<Application[]>('/applications') })
  const [draft, setDraft] = useState<Application>()
  const [remove, setRemove] = useState<Application>()
  const save = useMutation({ mutationFn: async (entry: Application) => entry.id
    ? (await api.patch<Application>(`/applications/${entry.id}`, entry)).data : post<Application>('/applications', entry),
    onSuccess: () => { setDraft(undefined); void query.invalidateQueries({ queryKey: ['applications'] }); toast('Application updated.') } })
  const destroy = useMutation({ mutationFn: (id: string) => api.delete(`/applications/${id}`), onSuccess: () => {
    setRemove(undefined); void query.invalidateQueries({ queryKey: ['applications'] }); toast('Application removed.')
  } })
  function field<K extends keyof Application>(key: K, value: Application[K]) {
    setDraft(current => current ? { ...current, [key]: value } : current)
  }
  function submit(event: FormEvent) { event.preventDefault(); if (draft) save.mutate(draft) }
  return <div className="stack"><Heading title="Application Tracker" description="Track your applications from saved opportunities to offers."
    actions={<Button onClick={() => setDraft({ ...blank })}><Plus size={17} /> Add application</Button>} />
    <ErrorNote error={data.error || save.error || destroy.error} />
    {draft && <Panel><PanelHeading title={draft.id ? 'Edit application' : 'New application'} />
      <form onSubmit={submit} className="stack"><div className="form-grid">
        <label>Company<input required maxLength={100} value={draft.company} onChange={event => field('company', event.target.value)} /></label>
        <label>Role title<input required maxLength={100} value={draft.title} onChange={event => field('title', event.target.value)} /></label>
        <label>Stage<select value={draft.stage} onChange={event => field('stage', event.target.value as Stage)}>{stages.map(stage => <option key={stage}>{stage}</option>)}</select></label>
        <label>Deadline<input type="date" value={draft.deadline || ''} onChange={event => field('deadline', event.target.value || null)} /></label>
        <label>Application link<input type="url" value={draft.link} onChange={event => field('link', event.target.value)} /></label>
        <label>Notes<textarea rows={3} maxLength={2000} value={draft.notes} onChange={event => field('notes', event.target.value)} /></label>
      </div><div className="inline"><Button disabled={save.isPending}>Save application</Button><Button type="button" variant="secondary" onClick={() => setDraft(undefined)}>Cancel</Button></div></form>
    </Panel>}
    {remove && <div className="notice error" role="alert">Remove {remove.title} at {remove.company}?
      <Button variant="danger" onClick={() => destroy.mutate(remove.id)} disabled={destroy.isPending}>Remove</Button>
      <Button variant="secondary" onClick={() => setRemove(undefined)}>Cancel</Button></div>}
    {data.isPending ? <Loading /> : <div className="kanban">{stages.map(stage => {
      const entries = data.data?.filter(item => item.stage === stage) || []
      return <section className="kanban-column" key={stage} aria-label={stage}><div className="inline space-between"><h2>{stage}</h2><Tag tone="neutral">{entries.length}</Tag></div>
        {entries.map(entry => <article className="kanban-card" key={entry.id}><h3>{entry.title}</h3><small>{entry.company}</small>
          {entry.deadline && <p className="muted">Due {dateLabel(entry.deadline)}</p>}
          {entry.notes && <p>{entry.notes}</p>}
          <label>Stage<select aria-label={`Stage for ${entry.title}`} value={entry.stage} disabled={save.isPending} onChange={event => save.mutate({ ...entry, stage: event.target.value as Stage })}>
            {stages.map(item => <option key={item}>{item}</option>)}</select></label>
          <div className="inline"><button className="icon" onClick={() => setDraft(entry)} aria-label={`Edit ${entry.title}`}><Pencil size={16} /></button>
            <button className="icon" onClick={() => setRemove(entry)} aria-label={`Remove ${entry.title}`}><Trash2 size={16} /></button>
            {entry.link && <a href={entry.link} target="_blank" rel="noreferrer" className="icon" aria-label="Open posting"><ExternalLink size={16} /></a>}</div>
        </article>)}
        {!entries.length && <p className="kanban-empty">No applications</p>}
      </section>
    })}</div>}
  </div>
}
