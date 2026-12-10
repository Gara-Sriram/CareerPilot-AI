import { type FormEvent, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Sparkles } from 'lucide-react'
import { Brand, Button, ErrorNote, Panel, Spinner } from '../components/ui'
import { post } from '../services/api'

export function Auth({ register }: { register: boolean }) {
  const navigate = useNavigate()
  const query = useQueryClient()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const action = useMutation({
    mutationFn: (kind: 'demo' | 'form') => post('/auth/' + (kind === 'demo' ? 'demo' : register ? 'register' : 'login'),
      kind === 'form' ? form : undefined),
    onSuccess: (_, kind) => { query.clear(); navigate(register && kind === 'form' ? '/onboarding' : '/dashboard') },
  })
  function submit(event: FormEvent) { event.preventDefault(); action.mutate('form') }
  return <main className="auth-screen"><Brand /><Panel className="auth-card">
    <h1>{register ? 'Create your account' : 'Welcome back'}</h1>
    <p>{register ? 'Set up your placement workspace.' : 'Sign in to your placement workspace.'}</p>
    <form onSubmit={submit} className="stack">
      {register && <label>Full name<input value={form.name} onChange={event => setForm({ ...form, name: event.target.value })} required maxLength={100} autoComplete="name" /></label>}
      <label>Email<input value={form.email} onChange={event => setForm({ ...form, email: event.target.value })} type="email" required autoComplete="email" /></label>
      <label>Password<input value={form.password} onChange={event => setForm({ ...form, password: event.target.value })}
        type="password" required minLength={8} maxLength={72} autoComplete={register ? 'new-password' : 'current-password'} /></label>
      <ErrorNote error={action.error} />
      <Button disabled={action.isPending}>{action.isPending ? <Spinner /> : <ArrowRight size={16} />}{register ? 'Create account' : 'Sign in'}</Button>
    </form>
    <Button variant="secondary" onClick={() => action.mutate('demo')} disabled={action.isPending}><Sparkles size={16} /> Try the demo</Button>
    <p className="auth-foot">{register ? 'Already have an account?' : 'New to CareerPilot?'} <Link to={register ? '/login' : '/register'}>{register ? 'Sign in' : 'Create an account'}</Link></p>
  </Panel></main>
}
