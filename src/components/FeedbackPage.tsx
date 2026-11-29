import { useRef, useState } from 'react'
import type { ReactNode } from 'react'
import type { Session } from '@supabase/supabase-js'
import { supabase } from '../lib/supabase'
import { searchFeedbackCourses } from '../lib/feedback'
import type { CourseGroup } from '../lib/feedback'
import ClassFeedback from './ClassFeedback'

type Course = CourseGroup
export default function FeedbackPage({ session, signIn }: { session: Session | null; signIn: ReactNode }) {
  return <>
    <div className="mb-4"><p className="text-primary fw-semibold mb-2">SHARE WHAT YOU LEARNED</p><h1 className="display-6 fw-bold">Class feedback</h1><p className="text-body-secondary">Help other PHM members know what to expect from a class.</p></div>
    {session?.user.app_metadata.provider === 'google' ? <FeedbackWorkspace key={session.user.id} /> : <section className="card border-0 shadow-sm"><div className="card-body p-4 p-md-5"><h2 className="h4">Sign in to leave feedback</h2><p className="text-body-secondary">Continue with Google to choose a class and share your experience. Your name and contact details won’t appear with your review.</p>{signIn}</div></section>}
  </>
}
function FeedbackWorkspace() {
  const [query, setQuery] = useState('')
  const [courses, setCourses] = useState<Course[]>([])
  const [selected, setSelected] = useState<Course | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [searched, setSearched] = useState(false)
  const request = useRef(0)
  async function search() {
    if (!supabase || query.trim().length < 2) return
    const ticket = ++request.current
    setBusy(true); setMessage(''); setSearched(false); setCourses([])
    try {
      const results = await searchFeedbackCourses(supabase, query)
      if (ticket === request.current) { setCourses(results); setSearched(true) }
    } catch (error) { if (ticket === request.current) setMessage(error instanceof Error ? error.message : 'Could not search courses. Please try again.') }
    finally { if (ticket === request.current) setBusy(false) }
  }
  if (selected) return <>
    <button className="btn btn-outline-primary mb-4" onClick={() => setSelected(null)}>Choose another class</button>
    <div className="card border-0 shadow-sm"><div className="card-body p-4"><p className="text-primary fw-semibold">{selected.course_code} · All semesters</p><h2 className="h4 mb-4">{selected.course_name}</h2><ClassFeedback key={selected.course_code} courseCode={selected.course_code} /></div></div>
  </>
  return <>
    <section className="card border-0 shadow-sm mb-4"><div className="card-body p-4"><h2 className="h5">Choose a class you’ve taken</h2><p className="text-body-secondary">Find a class across all semesters. Choose when you took it before sharing your experience. Enrollment is self-reported.</p><form onSubmit={e => { e.preventDefault(); void search() }}><div className="row g-3 align-items-end"><div className="col-md-6"><label className="form-label" htmlFor="feedback-course">Course code or title</label><input id="feedback-course" className="form-control" value={query} onChange={e => setQuery(e.target.value)} minLength={2} maxLength={100} placeholder="e.g. CS 173" required /></div><div className="col-md-3"><button className="btn btn-primary" disabled={busy || query.trim().length < 2}>{busy ? 'Searching…' : 'Find courses'}</button></div></div></form></div></section>
    {message && <div role="alert" className="alert alert-danger">{message}</div>}
    {searched && <div><p role="status" className="text-body-secondary">{courses.length} matching courses · All semesters</p>{courses.length === 0 && <p>No matching courses. Try another code or title.</p>}<div className="row g-3">{courses.map(course => <div className="col-12" key={course.course_code}><article className="card section-card border-0 shadow-sm"><div className="card-body p-4 d-flex flex-wrap align-items-center justify-content-between gap-3"><div><p className="text-primary fw-semibold mb-2">{course.course_code} · All semesters</p><h3 className="h5 mb-0">{course.course_name}</h3></div><button className="btn btn-outline-primary stretched-link" onClick={() => setSelected(course)}>View conversation<span className="visually-hidden"> for {course.course_code}</span></button></div></article></div>)}</div></div>}
  </>
}
