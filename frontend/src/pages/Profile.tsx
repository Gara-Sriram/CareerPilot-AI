import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useOutletContext } from 'react-router-dom'
import { ArrowRight, Download, Save, Trash2 } from 'lucide-react'
import { api, get, post } from '../services/api'
import { roles, type Profile as Student, type Run } from '../types'
import { Button, ErrorNote, Heading, Loading, Panel, PanelHeading, Spinner, useToast } from '../components/ui'

function ProfileForm({ data, onboarding }: { data: Student; onboarding: boolean }) {
  const query = useQueryClient()
  const navigate = useNavigate()
  const toast = useToast()
  const { setTheme } = useOutletContext<{ setTheme: (theme: Student['theme'] | null) => void }>()
  const [draft, setDraft] = useState(data)
  const [skills, setSkills] = useState(data.skills.join(', '))
  const [companies, setCompanies] = useState(data.companies.join(', '))
  const [file, setFile] = useState<File>()
  const save = useMutation({
    mutationFn: async () => {
      const split = (value: string) => value.split(',').map(item => item.trim()).filter(Boolean)
      await api.put('/profile', { ...draft, skills: split(skills), companies: split(companies) })
      if (onboarding && file) {
        const payload = new FormData()
        payload.set('file', file)
        await post('/resume/upload', payload)
      }
      return onboarding ? await post<Run>('/agents/run', { goal: 'prepare', duration: 7 }) : null
    },
    onSuccess: run => {
      setTheme(null)
      void query.invalidateQueries()
      toast('Profile saved.')
      if (run) navigate(`/activity?run=${run.id}`)
    },
  })
  function field<K extends keyof Student>(key: K, value: Student[K]) { setDraft({ ...draft, [key]: value }) }
  return <Panel><PanelHeading title={onboarding ? 'Career goal and availability' : 'Student profile'} />
    <form className="stack" onSubmit={(event: FormEvent) => { event.preventDefault(); save.mutate() }}>
      <div className="form-grid">
        <label>Full name<input required maxLength={100} value={draft.name} onChange={event => field('name', event.target.value)} /></label>
        <label>Education<input maxLength={200} placeholder="B.Tech in Electronics and Communication" value={draft.education} onChange={event => field('education', event.target.value)} /></label>
        <label>Graduation year<input type="number" min={1950} max={2100} value={draft.graduation_year ?? ''} onChange={event => field('graduation_year', event.target.value ? Number(event.target.value) : null)} /></label>
        <label>Target role<select value={draft.role} onChange={event => field('role', event.target.value as Student['role'])}>{roles.map(role => <option key={role}>{role}</option>)}</select></label>
        <label>Study hours per day<input required type="number" min=".5" max="12" step=".5" value={draft.hours} onChange={event => field('hours', Number(event.target.value))} /></label>
        <label>Placement deadline<input type="date" value={draft.deadline || ''} onChange={event => field('deadline', event.target.value || null)} /></label>
        <label>Existing skills<input value={skills} placeholder="Python, MongoDB, SQL" onChange={event => setSkills(event.target.value)} /><small>Separate skills with commas.</small></label>
        <label>Target companies<input value={companies} placeholder="Company names" onChange={event => setCompanies(event.target.value)} /><small>Separate companies with commas.</small></label>
        <label>Learning preference<select value={draft.learning_preference} onChange={event => field('learning_preference', event.target.value as Student['learning_preference'])}>
          <option value="balanced">Balanced</option><option value="projects">Projects</option><option value="reading">Documentation and reading</option></select></label>
        {onboarding ? <label>Resume PDF (optional)<input type="file" accept="application/pdf,.pdf" onChange={event => setFile(event.target.files?.[0])} /></label>
          : <label>Theme<select value={draft.theme} onChange={event => field('theme', event.target.value as Student['theme'])}><option value="dark">Dark</option><option value="light">Light</option></select></label>}
      </div>
      {!onboarding && <label className="check-label"><input type="checkbox" checked={draft.notifications} onChange={event => field('notifications', event.target.checked)} /> Show in-app workflow completion notifications</label>}
      <ErrorNote error={save.error} />
      <div><Button disabled={save.isPending}>{save.isPending ? <Spinner /> : onboarding ? <ArrowRight size={17} /> : <Save size={17} />}
        {onboarding ? 'Save and run preparation' : 'Save profile'}</Button></div>
    </form></Panel>
}

export function Profile({ onboarding = false }: { onboarding?: boolean }) {
  const query = useQueryClient()
  const navigate = useNavigate()
  const toast = useToast()
  const profile = useQuery({ queryKey: ['profile'], queryFn: () => get<Student>('/profile') })
  const [confirm, setConfirm] = useState<'memory' | 'account' | null>(null)
  const remove = useMutation({
    mutationFn: (kind: 'memory' | 'account') => api.delete(`/settings/${kind}`),
    onSuccess: (_, kind) => {
      setConfirm(null)
      if (kind === 'account') { query.clear(); navigate('/') }
      else { void query.invalidateQueries(); toast('Preparation memory cleared.') }
    },
  })
  const inspect = useMutation({ mutationFn: () => get<unknown>('/settings/export') })
  function download() {
    const href = URL.createObjectURL(new Blob([JSON.stringify(inspect.data, null, 2)], { type: 'application/json' }))
    const link = document.createElement('a')
    link.href = href
    link.download = 'careerpilot-data.json'
    link.click()
    setTimeout(() => URL.revokeObjectURL(href), 1000)
  }
  return <div className="stack">
    <Heading title={onboarding ? 'Set up your workspace' : 'Settings'} description={onboarding
      ? 'Tell the agents what you are aiming for and how much time you have.' : 'Manage your profile, appearance, and stored preparation data.'} />
    {profile.isPending ? <Loading /> : profile.data ? <ProfileForm key={JSON.stringify(profile.data)} data={profile.data} onboarding={onboarding} /> : <ErrorNote error={profile.error} />}
    {!onboarding && <Panel><PanelHeading title="Personal data" detail="Inspect or export the information stored for this account." />
      <div className="inline"><Button variant="secondary" onClick={() => inspect.mutate()} disabled={inspect.isPending}><Download size={16} /> Inspect stored data</Button>
        {inspect.data !== undefined && <Button variant="secondary" onClick={download}>Download JSON</Button>}</div>
      <ErrorNote error={inspect.error} />
      {inspect.data !== undefined && <details className="details"><summary>Stored data preview</summary><pre className="text-preview">{JSON.stringify(inspect.data, null, 2)}</pre></details>}
      <div className="danger-zone">
        <Button variant="danger" onClick={() => setConfirm('memory')}><Trash2 size={16} /> Clear preparation data</Button>
        <Button variant="danger" onClick={() => setConfirm('account')}><Trash2 size={16} /> Delete account</Button>
      </div>
      {confirm && <div className="notice error" role="alert"><div>
        <strong>{confirm === 'account' ? 'Permanently delete this account?' : 'Permanently clear your profile and preparation history?'}</strong>
        <div className="inline confirm-actions"><Button variant="danger" disabled={remove.isPending} onClick={() => remove.mutate(confirm)}>Confirm deletion</Button>
          <Button variant="secondary" onClick={() => setConfirm(null)}>Cancel</Button></div>
        <ErrorNote error={remove.error} /></div></div>}
    </Panel>}
  </div>
}
