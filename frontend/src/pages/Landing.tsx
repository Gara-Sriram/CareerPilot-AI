import { domAnimation, LazyMotion, m } from 'framer-motion'
import { Activity, ArrowDown, ArrowRight, AudioLines, BrainCircuit, ChevronRight, FileText, Network, Route,
  Sparkles, Target, Workflow } from 'lucide-react'
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { post } from '../services/api'
import { Brand, Button, ErrorNote, Spinner, Tag } from '../components/ui'

const steps = [
  { title: 'Understand your resume', copy: 'Extract skill evidence from your PDF and compare it with the requirements for your target role.', icon: FileText, example: 'Python and MongoDB found in project experience.' },
  { title: 'Plan what to learn', copy: 'Prioritize gaps and schedule practice around the time you can actually commit each day.', icon: Route, example: 'Docker and Redis assigned to the first week.' },
  { title: 'Practice and adapt', copy: 'Get a rubric-based interview report and see how weak topics change your next study sessions.', icon: AudioLines, example: 'Advanced SQL moved earlier after the mock interview.' },
]

export function Landing() {
  const navigate = useNavigate()
  const query = useQueryClient()
  const [selected, setSelected] = useState(0)
  const demo = useMutation({ mutationFn: () => post('/auth/demo'), onSuccess: () => {
    query.clear(); navigate('/dashboard')
  } })
  const StepIcon = steps[selected].icon
  return <div className="landing">
    <header className="landing-nav"><Brand /><nav aria-label="Site"><a href="#workflow">How it works</a><a href="#features">Features</a></nav>
      <div><Button asChild variant="ghost"><Link to="/login">Sign in</Link></Button><Button asChild><Link to="/register">Get started <ArrowRight size={16} /></Link></Button></div></header>
    <main>
      <section className="landing-hero">
        <div className="hero-copy">
          <Tag><Sparkles size={14} /> AI-powered placement preparation</Tag>
          <h1>Your next role<br />starts <em>here.</em></h1>
          <p>CareerPilot AI analyzes your resume, builds a preparation plan for your target role, and adjusts it as you practice.</p>
          <div className="hero-actions"><Button onClick={() => demo.mutate()} disabled={demo.isPending}>
            {demo.isPending ? <Spinner /> : <Sparkles size={17} />} Explore live demo
          </Button><Button asChild variant="secondary"><a href="#workflow">See how it works <ArrowDown size={16} /></a></Button></div>
          <ErrorNote error={demo.error} />
        </div>
        <LazyMotion features={domAnimation}><m.div className="product-card" initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: .38 }}>
          <div className="product-top"><img src="/mark.svg" width="32" height="32" alt="" />
            <div><strong>Preparation workflow</strong><small>Backend Developer · Example</small></div><span className="product-dots"><i /><i /><i /></span>
          </div>
          <div className="product-body"><div className="preview-tabs">{steps.map((step, index) =>
            <button key={step.title} onClick={() => setSelected(index)} aria-pressed={index === selected}><step.icon size={18} /><span>{step.title}</span><ChevronRight size={15} /></button>)}</div>
          <div className="preview-detail" key={selected}><div className="preview-icon"><StepIcon size={25} /></div><h2>{steps[selected].title}</h2><p>{steps[selected].copy}</p>
            <div className="preview-output"><Activity size={16} /><span>{steps[selected].example}</span></div>
          </div></div>
        </m.div></LazyMotion>
      </section>
      <section className="landing-section" id="workflow"><div className="landing-section-head"><h2>From resume to interview</h2>
        <p>Each step uses evidence from your work to decide what comes next.</p></div>
        <div className="landing-grid">{steps.map(step => <article key={step.title}><div className="feature-icon"><step.icon size={22} /></div>
          <h3>{step.title}</h3><p>{step.copy}</p></article>)}</div></section>
      <section className="landing-section features-section" id="features"><div className="landing-section-head"><h2>See what changed and why</h2></div>
        <div className="landing-grid">
          <article><div className="feature-icon"><Target size={22} /></div><h3>Evidence-based skill gaps</h3><p>See which skills appear in your resume and which you’ve demonstrated in practice.</p></article>
          <article><div className="feature-icon"><BrainCircuit size={22} /></div><h3>Adaptive roadmap</h3><p>Practice weak topics sooner while keeping the tasks you’ve finished.</p></article>
          <article><div className="feature-icon"><Network size={22} /></div><h3>Live agent activity</h3><p>Inspect real workflow events, tool calls, retries, and decisions.</p></article>
        </div>
      </section>
      <div className="landing-cta"><Workflow size={26} /><h2>Build your placement plan</h2><Button asChild><Link to="/register">Create an account <ArrowRight size={16} /></Link></Button></div>
    </main>
    <footer className="landing-footer"><Brand /><span>Your Autonomous AI Career Strategist</span><a href="#workflow">How it works</a></footer>
  </div>
}
