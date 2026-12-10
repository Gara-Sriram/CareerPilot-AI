import { useQuery } from '@tanstack/react-query'
import { ErrorNote, Loading, Panel, PanelHeading, Tag } from '../components/ui'
import { dateLabel, get } from '../services/api'
import type { Answer, Roadmap, Task } from '../types'

type Comparison = {
  previous: Roadmap | null
  interview: {
    run_id: string
    accuracy_threshold: number
    answer: Pick<Answer, 'topic' | 'accuracy' | 'answer' | 'feedback' | 'missing_concepts'> | null
  } | null
}

function compareTasks(previous: Task[], current: Task[]) {
  const unmatched = [...previous]
  const matches = new Map<string, Task>()
  const sameExercise = (before: Task, after: Task) =>
    !before.complete && before.topic === after.topic && before.exercise === after.exercise

  function matchTasks(isMatch: (before: Task, after: Task) => boolean) {
    for (const task of current) {
      if (matches.has(task.id)) continue
      const index = unmatched.findIndex(before => isMatch(before, task))
      if (index < 0) continue
      const [before] = unmatched.splice(index, 1)
      matches.set(task.id, before)
    }
  }

  // Replanning retains IDs for completed tasks and recreates unfinished exercises.
  matchTasks((before, after) => before.id === after.id)
  matchTasks((before, after) => sameExercise(before, after) && before.date === after.date)
  matchTasks(sameExercise)

  const added = current.filter(task => !matches.has(task.id))
  const moved = current.flatMap(task => {
    const before = matches.get(task.id)
    return before && (before.day !== task.day || before.date !== task.date)
      ? [{ before, after: task }]
      : []
  })
  const kept = current.filter(task => matches.get(task.id)?.complete).length
  return { added, moved, removed: unmatched, kept }
}

function ScheduleDay({ task }: { task: Task }) {
  return <>Day {task.day} <small className="muted">({dateLabel(task.date)})</small></>
}

function ScheduleChanges({ previous, active }: { previous: Roadmap | null; active: Roadmap }) {
  if (!previous && active.version > 1) return <p className="muted">The previous roadmap version is unavailable.</p>
  const { added, moved, removed, kept } = compareTasks(previous?.tasks ?? [], active.tasks)
  return <div>
    {kept > 0 && <p className="muted">{kept} completed {kept === 1 ? 'task' : 'tasks'} carried over</p>}
    {added.length || moved.length || removed.length ? <div className="table-scroll">
      <table className="roadmap-change-table">
        <caption className="sr-only">Schedule changes</caption>
        <thead><tr><th scope="col">Task</th><th scope="col">Previous</th><th scope="col">New schedule</th><th scope="col">Change</th></tr></thead>
        <tbody>
          {moved.map(({ before, after }) => <tr key={after.id}>
            <th scope="row">{after.title}</th>
            <td><ScheduleDay task={before} /></td><td><ScheduleDay task={after} /></td>
            <td><Tag tone="cyan">Moved</Tag></td>
          </tr>)}
          {added.map(task => <tr key={task.id}>
            <th scope="row">{task.title}</th>
            <td aria-label="No previous day">&mdash;</td><td><ScheduleDay task={task} /></td>
            <td><Tag tone="mint">New</Tag></td>
          </tr>)}
          {removed.map(task => <tr key={task.id}>
            <th scope="row">{task.title}</th>
            <td><ScheduleDay task={task} /></td><td aria-label="Removed from schedule">&mdash;</td>
            <td><Tag tone="neutral">Removed</Tag></td>
          </tr>)}
        </tbody>
      </table>
    </div> : <p className="muted">The scheduled tasks stayed the same.</p>}
  </div>
}

export function RoadmapChanges({ active }: { active: Roadmap }) {
  const comparison = useQuery({
    queryKey: ['roadmap', 'comparison', active.id],
    queryFn: () => get<Comparison>(`/roadmap/history/${active.id}/comparison`),
  })
  const previous = comparison.data?.previous
  const interview = comparison.data?.interview
  if (active.version === 1 && !interview && !active.focus) return null

  const answer = interview?.answer
  const excerpt = answer && (answer.answer.length > 240 ? answer.answer.slice(0, 237).trimEnd() + '...' : answer.answer)
  return <Panel>
    <PanelHeading
      title="What changed"
      detail={previous ? `Version ${previous.version} to version ${active.version}` : undefined}
      to={interview ? `/activity?run=${encodeURIComponent(interview.run_id)}` : undefined}
      action="View Agent Activity run"
    />
    {comparison.isPending && <Loading />}
    <ErrorNote error={comparison.error} />
    {comparison.data && <div className="stack">
      {answer && interview ? <div className="roadmap-trigger">
        <h3>Interview evidence</h3>
        <p><strong>{answer.topic}</strong> scored <strong>{answer.accuracy}% accuracy</strong>, below the {interview.accuracy_threshold}% threshold for replanning.</p>
        <blockquote>{excerpt}</blockquote>
        <p>{answer.missing_concepts?.[0] ? <>Next concept to practice <strong>{answer.missing_concepts[0]}</strong></> : answer.feedback}</p>
      </div> : (interview || active.focus) && <p className="muted">Interview evidence is unavailable for this version.</p>}
      <ScheduleChanges previous={comparison.data.previous} active={active} />
    </div>}
  </Panel>
}
