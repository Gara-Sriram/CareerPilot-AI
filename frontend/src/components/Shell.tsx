import { Activity, ArrowUpRight, BriefcaseBusiness, CalendarDays, ChartNoAxesCombined, ChevronRight,
  FileText, LayoutGrid, LogOut, Menu, Mic, Moon, Settings, Sparkles, Sun, X } from 'lucide-react'
import { Suspense, useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { get, post } from '../services/api'
import type { Profile, User } from '../types'
import { Brand, Button, ErrorNote, Loading, Tag } from './ui'

const menu = [
  { title: 'Workspace', items: [
    { path: '/dashboard', name: 'Overview', icon: LayoutGrid },
    { path: '/resume', name: 'Resume Analyzer', icon: FileText },
    { path: '/jobs', name: 'Job Discovery', icon: BriefcaseBusiness },
    { path: '/skills', name: 'Skill Gaps', icon: ChartNoAxesCombined },
    { path: '/roadmap', name: 'My Roadmap', icon: CalendarDays },
    { path: '/interviews', name: 'Mock Interviews', icon: Mic },
  ] },
  { title: 'Manage', items: [
    { path: '/applications', name: 'Applications', icon: ArrowUpRight },
    { path: '/activity', name: 'Agent Activity', icon: Activity },
    { path: '/settings', name: 'Settings', icon: Settings },
  ] },
]

export function Shell({ user }: { user: User }) {
  const location = useLocation()
  const navigate = useNavigate()
  const query = useQueryClient()
  const [open, show] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light' | null>(null)
  const [error, setError] = useState<unknown>()
  const { data: profile } = useQuery({ queryKey: ['profile'], queryFn: () => get<Profile>('/profile') })
  const selectedTheme = theme || profile?.theme || 'dark'
  useEffect(() => {
    document.documentElement.dataset.theme = selectedTheme
    return () => { delete document.documentElement.dataset.theme }
  }, [selectedTheme])
  useEffect(() => {
    if (!open) return
    const close = (event: KeyboardEvent) => { if (event.key === 'Escape') show(false) }
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [open])
  const name = profile?.name || user.name
  const initials = name.split(' ').filter(Boolean).map(word => word[0]).slice(0, 2).join('')
  const current = menu.flatMap(group => group.items).find(item => item.path === location.pathname)
  async function logout() {
    try {
      await post('/auth/logout')
      query.clear()
      navigate('/')
    } catch (err) {
      setError(err)
    }
  }
  return <div className="shell">
    {open && <button className="sidebar-scrim" onClick={() => show(false)} aria-label="Close navigation" />}
    <aside id="workspace-sidebar" className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <div className="sidebar-brand"><Brand to="/dashboard" /><button className="icon mobile-close" onClick={() => show(false)} aria-label="Close navigation"><X size={20} /></button></div>
      <div className="workspace-label"><div className="workspace-icon"><Sparkles size={16} /></div><div><strong>Placement workspace</strong><small>{user.demo ? 'Demo account' : 'Personal workspace'}</small></div></div>
      <nav aria-label="Workspace">{menu.map(group => <div className="nav-group" key={group.title}>
        <div className="nav-caption">{group.title}</div>
        {group.items.map(({ path, name: label, icon: Icon }) => <NavLink end key={path} to={path} onClick={() => show(false)}>
          <Icon size={18} />{label}{path === '/activity' && <i className="nav-dot" />}
        </NavLink>)}</div>)}</nav>
      <div className="sidebar-account"><Link to="/settings" onClick={() => show(false)} className="account-info"><span className="avatar">{initials}</span>
        <span><strong>{name}</strong><small>{user.demo ? 'Demo student' : 'Student'}</small></span></Link>
        <button className="icon" onClick={logout} aria-label="Sign out" title="Sign out"><LogOut size={17} /></button></div>
    </aside>
    <div className="workarea">
      <header className="topbar">
        <div className="breadcrumbs"><button className="icon menu-button" aria-label="Open navigation" aria-controls="workspace-sidebar" aria-expanded={open} onClick={() => show(true)}><Menu size={22} /></button><span>Workspace</span><ChevronRight size={14} /><strong>{current?.name || 'Overview'}</strong></div>
        <div className="top-actions">{user.demo && <Tag tone="cyan"><i className="status-dot" />Demo mode</Tag>}
          <Button asChild variant="ghost" className="top-activity"><Link to="/activity"><Activity size={17} /> Activity</Link></Button>
          <button className="icon theme-button" onClick={() => setTheme(selectedTheme === 'dark' ? 'light' : 'dark')} aria-label="Toggle theme">
            {selectedTheme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
          </button></div>
      </header>
      <main className="workspace-main"><ErrorNote error={error} /><Suspense fallback={<Loading />}><Outlet context={{ user, setTheme }} /></Suspense></main>
    </div>
  </div>
}
