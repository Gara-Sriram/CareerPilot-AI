import { useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Bookmark, BriefcaseBusiness, ChartNoAxesCombined, ExternalLink, ScanLine, Search, Sparkles, UploadCloud } from 'lucide-react'
import { Button, Empty, ErrorNote, Heading, Loading, Panel, PanelHeading, Spinner, Tag, Tokens, useToast } from '../components/ui'
import { get, percent, post } from '../services/api'
import type { Job, Resume, Run, Skills as SkillData } from '../types'
import { SkillRadar } from './Dashboard'

export function ResumePage() {
  const query = useQueryClient()
  const navigate = useNavigate()
  const toast = useToast()
  const { data, error, isPending } = useQuery({ queryKey: ['resume'], queryFn: () => get<Resume | null>('/resume/results') })
  const fileRef = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const upload = useMutation({ mutationFn: (file: File) => {
    const form = new FormData()
    form.set('file', file)
    return post<Resume>('/resume/upload', form)
  }, onSuccess: result => {
    query.setQueryData(['resume'], result)
    void query.invalidateQueries({ queryKey: ['dashboard'] })
    toast('Resume extracted.')
  } })
  const analyze = useMutation({ mutationFn: () => post<Run>('/agents/run', { goal: 'prepare' }),
    onSuccess: run => navigate(`/activity?run=${run.id}`) })
  const result = data?.result
  return <div className="stack">
    <Heading title="Resume Analyzer" description="Inspect the skills and qualifications extracted from your PDF." actions={
      <Button onClick={() => analyze.mutate()} disabled={!data || analyze.isPending}><Sparkles size={16} /> Run preparation workflow</Button>} />
    <Panel><PanelHeading title="Resume PDF" detail="Upload a searchable PDF up to 5 MB and 15 pages." />
      <div className={`upload-zone ${drag ? 'dragging' : ''}`} onDragOver={event => { event.preventDefault(); setDrag(true) }}
        onDragLeave={() => setDrag(false)} onDrop={event => {
          event.preventDefault(); setDrag(false)
          if (!upload.isPending && event.dataTransfer.files[0]) upload.mutate(event.dataTransfer.files[0])
        }}>
        <div className="empty-icon">{upload.isPending ? <Spinner /> : <UploadCloud size={26} />}</div>
        <strong>{data ? data.name : 'Drop your resume here'}</strong>
        <input ref={fileRef} aria-label="Resume PDF" hidden type="file" accept="application/pdf,.pdf" onChange={event => {
          const file = event.target.files?.[0]
          if (file) upload.mutate(file)
          event.target.value = ''
        }} />
        <Button variant="secondary" onClick={() => fileRef.current?.click()} disabled={upload.isPending}>{data ? 'Replace PDF' : 'Choose PDF'}</Button>
      </div><ErrorNote error={upload.error || analyze.error || error} /></Panel>
    {isPending && <Loading />}
    {result && data && <>
      <div className="two-columns"><Panel><PanelHeading title="Compatibility" detail={result.basis} />
        <div className="large-stat">{percent(result.score)}</div><h3>Extracted skills</h3><Tokens items={result.skills} />
        <h3>Missing target keywords</h3>{result.missing_keywords.length ? <Tokens items={result.missing_keywords} tone="amber" /> : <p className="muted">No missing keywords detected.</p>}
      </Panel>
      <Panel><PanelHeading title="Resume improvements" /><h3>Strengths</h3>
        <ul className="detail-list">{result.strengths.map(item => <li key={item}>{item}</li>)}</ul>
        <h3>Suggested next edits</h3><ul className="detail-list">{result.improvements.map(item => <li key={item}>{item}</li>)}</ul>
      </Panel></div>
      <Panel><PanelHeading title="Section evidence" />{Object.entries(result.sections).map(([key, text]) =>
        <details className="details" key={key}><summary className="capitalize">{key} <Tag tone={text ? 'mint' : 'amber'}>{text ? 'Detected' : 'Missing'}</Tag></summary>
          <p className="preserve-lines">{text || 'No evidence grouped under this heading.'}</p></details>)}
        <details className="details"><summary><ScanLine size={16} /> Extracted text</summary><pre className="text-preview">{data.text}</pre></details>
      </Panel>
    </>}
  </div>
}

function JobCard({ job, select, save, pending }: { job: Job; select: (job: Job) => void; save: (job: Job) => void; pending: boolean }) {
  return <Panel className="job-card"><div className="inline space-between"><div className="metric-icon violet"><BriefcaseBusiness size={19} /></div>
    <Tag tone={job.source === 'Sample' ? 'neutral' : 'cyan'}>{job.source}</Tag></div>
    <h2>{job.title}</h2><p>{[job.company, job.location, job.experience].filter(Boolean).join(' · ')}</p>
    <Tag tone="mint">{percent(job.match)} skill match</Tag>
    <h3>Required skills</h3>{job.required.length ? <Tokens items={job.required} /> : <p className="muted">No supported skills detected.</p>}
    {job.preferred.length > 0 && <><h3>Preferred skills</h3><Tokens items={job.preferred} tone="neutral" /></>}
    {job.missing.length > 0 && <><h3>Missing skills</h3><Tokens items={job.missing} tone="amber" /></>}
    <p className="muted">Eligibility · {job.eligibility}</p>
    <div className="inline job-actions">
      <Button variant="secondary" onClick={() => select(job)} disabled={pending}>Set as target</Button>
      <Button variant="ghost" onClick={() => save(job)} disabled={pending}><Bookmark size={16} /> Save</Button>
      {job.link && <a className="text-link" href={job.link} target="_blank" rel="noreferrer">Original posting <ExternalLink size={14} /></a>}
    </div>
  </Panel>
}

export function Jobs() {
  const toast = useToast()
  const navigate = useNavigate()
  const [filters, setFilters] = useState({ q: '', location: '', experience: '' })
  const [applied, setApplied] = useState(filters)
  const [description, setDescription] = useState({ title: '', description: '' })
  const jobs = useQuery({ queryKey: ['jobs', applied], queryFn: () =>
    get<{ items: Job[]; notice: string }>(`/jobs/search?${new URLSearchParams(applied)}`) })
  const analyze = useMutation({ mutationFn: () => post<Job>('/jobs/analyze-description', description), onSuccess: () => toast('Job description analyzed and set as your target.') })
  const target = useMutation({ mutationFn: (job: Job) => post('/jobs/match', { id: job.id }), onSuccess: () => toast('Target selected. Run preparation to update the roadmap.') })
  const save = useMutation({ mutationFn: (job: Job) => post('/jobs/save', { id: job.id }), onSuccess: () => toast('Added to the application tracker.') })
  const run = useMutation({ mutationFn: () => post<Run>('/agents/run', { goal: 'prepare' }), onSuccess: result => navigate(`/activity?run=${result.id}`) })
  const busy = target.isPending || save.isPending || analyze.isPending || run.isPending
  function submit(event: FormEvent) { event.preventDefault(); setApplied(filters) }
  return <div className="stack">
    <Heading title="Job Discovery" description="Compare job requirements with the skills you already have."
      actions={<Button onClick={() => run.mutate()} disabled={busy}><Sparkles size={16} /> Run preparation</Button>} />
    <Panel><form className="filter-grid" onSubmit={submit}>
      <label>Role or keyword<input value={filters.q} onChange={event => setFilters({ ...filters, q: event.target.value })} placeholder="Backend Developer" /></label>
      <label>Location<input value={filters.location} onChange={event => setFilters({ ...filters, location: event.target.value })} placeholder="Bengaluru or remote" /></label>
      <label>Experience<select value={filters.experience} onChange={event => setFilters({ ...filters, experience: event.target.value })}>
        <option value="">Any experience</option><option>Entry level</option><option>1 year</option><option>2 years</option><option>3 years</option></select></label>
      <Button><Search size={16} /> Search</Button>
    </form></Panel>
    <ErrorNote error={jobs.error || analyze.error || target.error || save.error || run.error} />
    <Panel><details><summary className="summary-heading">Analyze a pasted job description</summary>
      <form className="stack detail-form" onSubmit={event => { event.preventDefault(); analyze.mutate() }}>
        <label>Job title<input value={description.title} onChange={event => setDescription({ ...description, title: event.target.value })} required maxLength={100} /></label>
        <label>Job description<textarea value={description.description} onChange={event => setDescription({ ...description, description: event.target.value })}
          rows={5} minLength={20} maxLength={12000} required placeholder="Paste responsibilities, required skills, and preferred qualifications." /></label>
        <div><Button disabled={busy}>Analyze and set as target</Button></div>
      </form></details></Panel>
    {analyze.data && <JobCard job={analyze.data} pending={busy} select={target.mutate} save={save.mutate} />}
    {jobs.isPending ? <Loading /> : <><p className="muted">{jobs.data?.notice}</p>
      {jobs.data?.items.length ? <div className="three-columns">{jobs.data.items.map(job => <JobCard key={job.id} job={job} pending={busy} select={target.mutate} save={save.mutate} />)}</div>
        : <Panel><Empty icon={BriefcaseBusiness} title="No jobs match these filters" detail="Try another role, broaden the location, or analyze a pasted description." /></Panel>}</>}
  </div>
}

export function Skills() {
  const navigate = useNavigate()
  const { data, error, isPending } = useQuery({ queryKey: ['skills'], queryFn: () => get<SkillData | null>('/skills') })
  const analyze = useMutation({ mutationFn: () => post<Run>('/skills/analyze'), onSuccess: run => navigate(`/activity?run=${run.id}`) })
  return <div className="stack"><Heading title="Skill Gap Analysis" description="See the evidence behind your placement readiness estimate."
    actions={<Button onClick={() => analyze.mutate()} disabled={analyze.isPending}><Sparkles size={16} /> Analyze skills</Button>} />
    <ErrorNote error={error || analyze.error} />
    {isPending ? <Loading /> : !data ? <Panel><Empty title="No skill analysis yet" icon={ChartNoAxesCombined}
      detail="Use your profile, resume, and target requirements to generate a skill comparison." /></Panel> : <>
      <div className="two-columns"><Panel><PanelHeading title="Estimated placement readiness" />
        <div className="large-stat">{percent(data.readiness)}</div><p className="muted">{data.basis}</p>
        <p className="muted">Preparation estimates show suggested practice hours for each skill.</p></Panel>
        <Panel><PanelHeading title="Current vs. required" /><SkillRadar items={data.items} /></Panel></div>
      <Panel><PanelHeading title="Skill evidence and learning priorities" />
        <div className="table-scroll"><table><thead><tr><th>Skill</th><th>Proficiency</th><th>Priority</th><th>Evidence</th><th>Practice</th></tr></thead>
          <tbody>{data.items.map(item => <tr key={item.skill}><td><strong>{item.skill}</strong><small>{item.required ? 'Required' : 'Preferred'}</small></td>
            <td><Tag tone="neutral">{item.level}</Tag></td><td><Tag tone={item.priority === 'High' ? 'amber' : 'mint'}>{item.priority}</Tag></td>
            <td>{item.evidence}</td><td>{item.activity} <small>{item.hours} hours</small></td></tr>)}</tbody></table></div>
      </Panel>
    </>}
  </div>
}
