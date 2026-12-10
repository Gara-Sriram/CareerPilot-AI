import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import { Button, ErrorNote, Progress } from './ui'
import { TaskRow } from '../pages/Dashboard'
import type { Task } from '../types'

afterEach(cleanup)

it('renders an accessible navigation button', () => {
  render(<MemoryRouter><Button asChild><a href="/roadmap">Open roadmap</a></Button></MemoryRouter>)
  expect(screen.getByRole('link', { name: 'Open roadmap' }).getAttribute('href')).toBe('/roadmap')
})

it('exposes completion and server errors to assistive technology', () => {
  render(<><Progress value={42} /><ErrorNote error="Workflow failed" /></>)
  expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('42')
  expect(screen.getByRole('alert').textContent).toContain('Workflow failed')
})

it('toggles a task with accessible completed state', () => {
  const task: Task = { id: 'abc', day: 1, date: '2026-12-10', title: 'Docker practice', topic: 'Docker',
    objective: 'Docker basics', exercise: 'Build an image', assessment: 'Verify layers', minutes: 90,
    difficulty: 'Beginner', complete: false }
  const toggle = vi.fn()
  const { rerender } = render(<TaskRow task={task} toggle={toggle} />)
  fireEvent.click(screen.getByRole('button', { name: 'Complete Docker practice' }))
  expect(toggle).toHaveBeenCalledWith(task)
  rerender(<TaskRow task={{ ...task, complete: true }} toggle={toggle} />)
  expect(screen.getByRole('button', { name: 'Reopen Docker practice' }).getAttribute('aria-pressed')).toBe('true')
})
