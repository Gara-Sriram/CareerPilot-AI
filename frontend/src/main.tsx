import { lazy, StrictMode, Suspense, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query'
import axios from 'axios'
import { Shell } from './components/Shell'
import { Brand, Button, ErrorNote, Loading, ToastProvider } from './components/ui'
import { get } from './services/api'
import type { User } from './types'
import { Landing } from './pages/Landing'
import { Auth } from './pages/Auth'
import './styles.css'

const Dashboard = lazy(() => import('./pages/Dashboard').then(page => ({ default: page.Dashboard })))
const Profile = lazy(() => import('./pages/Profile').then(page => ({ default: page.Profile })))
const Jobs = lazy(() => import('./pages/Preparation').then(page => ({ default: page.Jobs })))
const ResumePage = lazy(() => import('./pages/Preparation').then(page => ({ default: page.ResumePage })))
const Skills = lazy(() => import('./pages/Preparation').then(page => ({ default: page.Skills })))
const Roadmap = lazy(() => import('./pages/Roadmap').then(page => ({ default: page.Roadmap })))
const Interviews = lazy(() => import('./pages/Interview').then(page => ({ default: page.Interviews })))
const Applications = lazy(() => import('./pages/Applications').then(page => ({ default: page.Applications })))
const Activity = lazy(() => import('./pages/Activity').then(page => ({ default: page.Activity })))

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 10000, retry: false } } })

function Protected() {
  const user = useQuery({ queryKey: ['me'], queryFn: () => get<User>('/auth/me'), staleTime: 60_000 })
  if (user.isPending) return <div className="auth-screen"><Brand /><Loading /></div>
  if (axios.isAxiosError(user.error) && user.error.response?.status === 401) return <Navigate to="/login" replace />
  if (!user.data) return <div className="auth-screen"><Brand /><ErrorNote error={user.error} /><Button onClick={() => void user.refetch()}>Retry</Button></div>
  return <Shell user={user.data} />
}

function AppRoutes() {
  const { pathname } = useLocation()
  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  return <Routes>
    <Route path="/" element={<Landing />} />
    <Route path="/login" element={<Auth key="login" register={false} />} />
    <Route path="/register" element={<Auth key="registration" register />} />
    <Route element={<Protected />}>
      <Route path="/onboarding" element={<Profile key="onboarding" onboarding />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/resume" element={<ResumePage />} />
      <Route path="/jobs" element={<Jobs />} />
      <Route path="/skills" element={<Skills />} />
      <Route path="/roadmap" element={<Roadmap />} />
      <Route path="/interviews" element={<Interviews />} />
      <Route path="/applications" element={<Applications />} />
      <Route path="/activity" element={<Activity />} />
      <Route path="/settings" element={<Profile key="settings" />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
}

createRoot(document.getElementById('root')!).render(
  <StrictMode><QueryClientProvider client={client}><BrowserRouter><ToastProvider><Suspense fallback={<Loading />}><AppRoutes /></Suspense></ToastProvider></BrowserRouter></QueryClientProvider></StrictMode>,
)
