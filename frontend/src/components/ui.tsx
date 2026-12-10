import { Slot } from '@radix-ui/react-slot'
import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { AlertCircle, Check, ChevronRight, CircleDashed, LoaderCircle, type LucideIcon, X } from 'lucide-react'
import { createContext, useContext, useEffect, useState, type ButtonHTMLAttributes, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { message } from '../services/api'

export function Button({ asChild, variant = 'primary', className = '', ...props }:
  ButtonHTMLAttributes<HTMLButtonElement> & { asChild?: boolean; variant?: 'primary' | 'secondary' | 'ghost' | 'danger' }) {
  const Component = asChild ? Slot : 'button'
  return <Component className={twMerge(clsx('button', `button-${variant}`, className))} {...props} />
}

export function Brand({ to = '/' }: { to?: string }) {
  return <Link to={to} className="brand"><img src="/mark.svg" alt="" width="36" height="36" /><span>CareerPilot <b>AI</b></span></Link>
}

export function Panel({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>{children}</section>
}

export function Heading({ title, description, actions }: { title: string; description: string; actions?: ReactNode }) {
  return <header className="page-heading"><div><h1>{title}</h1><p>{description}</p></div>{actions}</header>
}

export function PanelHeading({ title, detail, to, action }: { title: string; detail?: string; to?: string; action?: string }) {
  return <div className="panel-heading"><div><h2>{title}</h2>{detail && <p>{detail}</p>}</div>
    {to && <Link className="text-link" to={to}>{action || 'View all'} <ChevronRight size={15} /></Link>}</div>
}

export function Empty({ title, detail, icon: Icon = CircleDashed, children }: {
  title: string; detail?: string; icon?: LucideIcon; children?: ReactNode
}) {
  return <div className="empty"><div className="empty-icon"><Icon size={22} /></div><strong>{title}</strong>
    {detail && <p>{detail}</p>}{children}</div>
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null
  return <div role="alert" className="notice error"><AlertCircle size={17} />{typeof error === 'string' ? error : message(error)}</div>
}

export function Loading() {
  return <div role="status" aria-label="Loading" className="loading"><div /><div /><div /></div>
}

export function Spinner() {
  return <LoaderCircle aria-hidden="true" className="spin" size={16} />
}

export function Tag({ children, tone = 'violet' }: { children: ReactNode; tone?: string }) {
  return <span className={`tag tag-${tone}`}>{children}</span>
}

export function Progress({ value }: { value: number }) {
  return <div className="progress" role="progressbar" aria-label="Completion" aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${value}%` }} /></div>
}

export function Tokens({ items, tone }: { items: string[]; tone?: string }) {
  return <div className="tokens">{items.map(item => <Tag key={item} tone={tone}>{item}</Tag>)}</div>
}

const Toast = createContext<(text: string) => void>(() => {})

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState('')
  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(''), 5000)
    return () => clearTimeout(timer)
  }, [toast])
  return <Toast.Provider value={text => setToast(text)}>{children}{toast &&
    <div className="toast" role="status"><Check size={17} />{toast}<button aria-label="Dismiss notification" onClick={() => setToast('')}><X size={16} /></button></div>}
  </Toast.Provider>
}

export const useToast = () => useContext(Toast)
