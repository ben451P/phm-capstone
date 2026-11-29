import { useEffect, useRef, useState } from 'react'
import { rpc, supabase } from '../lib/supabase'
import { instructorStats, loadCourseReviews, loadFeedbackCatalog } from '../lib/feedback'
import type { Review, FeedbackSection as Section, Offering, Stat } from '../lib/feedback'
import SemesterPicker from './SemesterPicker'
export function InstructorCards({ stats }: { stats: Stat[] }) {
  return <section aria-label="Instructor ratings" className="mb-4"><h3 className="h5">The instructor perspective</h3><p className="text-body-secondary">Student experience ratings for this class across the selected semesters. Small samples are an early signal, not a verdict.</p>
    <div className="row g-3">{stats.map(stat => <div className="col-sm-6 col-xl-4" key={stat.instructor}><article className="card h-100 instructor-card"><div className="card-body"><h4 className="h6">{stat.instructor}</h4><p className="mb-2"><strong className="display-6">{stat.average_rating === null ? '—' : Number(stat.average_rating).toFixed(1)}</strong><span className="text-body-secondary"> / 5</span></p><p className="mb-0 text-body-secondary">{stat.review_count} {Number(stat.review_count) === 1 ? 'review' : 'reviews'} · {Number(stat.review_count) === 0 ? 'Start the conversation' : Number(stat.review_count) < 5 ? 'Early impressions' : 'Student experiences'}</p></div></article></div>)}</div>
    {!stats.length && <p className="text-body-secondary">Instructor ratings will appear when instructor information is available.</p>}
  </section>
}
export default function ClassFeedback({ courseCode }: { courseCode: string }) {
  const [reviews, setReviews] = useState<Review[]>([])
  const [sections, setSections] = useState<Section[]>([])
  const [offerings, setOfferings] = useState<Offering[]>([])
  const [semester, setSemester] = useState('')
  const [filterTerms, setFilterTerms] = useState<string[]>([])
  const [visibleCount, setVisibleCount] = useState(20)
  const [sectionId, setSectionId] = useState('')
  const [rating, setRating] = useState(0)
  const [body, setBody] = useState('')
  const [composing, setComposing] = useState(false)
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(true)
  const [ready, setReady] = useState(false)
  const [message, setMessage] = useState('')
  const [deleteId, setDeleteId] = useState<number | null>(null)
  const lifecycle = useRef<AbortController | null>(null)
  const editor = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    const controller = new AbortController()
    lifecycle.current = controller
    async function load() {
      if (!supabase) throw new Error('Database connection unavailable.')
      const catalog = await loadFeedbackCatalog(supabase, courseCode)
      const rows = await loadCourseReviews(supabase, catalog.offerings)
      if (!controller.signal.aborted) { setOfferings(catalog.offerings); setSections(catalog.sections); setReviews(rows); setReady(true) }
    }
    void load().catch((e: Error) => { if (!controller.signal.aborted) setMessage(`Feedback unavailable: ${e.message}`) }).finally(() => { if (!controller.signal.aborted) setBusy(false) })
    return () => controller.abort()
  }, [courseCode])
  async function act(action: 'save' | 'delete') {
    const controller = lifecycle.current!
    setBusy(true); setMessage('')
    let saved = false
    try {
      if (action === 'save') { await rpc('feedback_save', { selected_section: Number(sectionId), stars: rating, review_text: body.trim() }); saved = true }
      if (action === 'delete') { await rpc('feedback_delete', { selected_review: deleteId }); saved = true }
      if (!supabase) throw new Error('Database connection unavailable.')
      const rows = await loadCourseReviews(supabase, offerings)
      if (controller.signal.aborted) return
      setReviews(rows); setDeleteId(null); setVisibleCount(20)
      setBody(''); setRating(0); setSectionId(''); setSemester(''); setComposing(false)
      setMessage(action === 'save' ? 'Your feedback was saved.' : 'Your feedback was deleted.')
    } catch (e) { if (!controller.signal.aborted) setMessage(saved ? 'Your change was saved, but the conversation could not refresh. Reload to see it.' : e instanceof Error ? e.message : 'Unable to update feedback. Please retry.') }
    finally { if (!controller.signal.aborted) setBusy(false) }
  }
  const semesters = [...new Set(offerings.map(offering => offering.semester_id))]
  const selectedOffering = offerings.find(offering => offering.semester_id === semester)
  const selectableSections = sections.filter(section => section.course_id === selectedOffering?.course_id)
  const filteredReviews = reviews.filter(review => !filterTerms.length || filterTerms.includes(review.semester_id))
  const filteredCourses = new Set(offerings.filter(offering => !filterTerms.length || filterTerms.includes(offering.semester_id)).map(offering => offering.course_id))
  const stats = instructorStats(sections.filter(section => filteredCourses.has(section.course_id)), filteredReviews)
  return <div>
    {message && <div role="alert" className="alert alert-info">{message}</div>}
    {busy && <div role="status" className="text-primary mb-3">Loading feedback…</div>}
    {ready && <>
      <SemesterPicker semesters={semesters} selected={filterTerms} multiple onChange={values => { setFilterTerms(values); setVisibleCount(20) }} />
      <InstructorCards stats={stats} />
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-4"><div><h3 className="h4 mb-1">The conversation</h3><p className="text-body-secondary mb-0">All semesters and sections, one class. Find the experience behind the score.</p></div><button className="btn btn-primary" disabled={busy || !sections.length} onClick={() => { setEditing(false); setSemester(''); setSectionId(''); setRating(0); setBody(''); setComposing(true) }}>{reviews.length ? 'Add to the conversation' : 'Start the conversation'}</button></div>
      {!sections.length && <p role="status">Sections have not been imported for this class yet. Feedback opens once they’re available.</p>}
      {composing && <form className="border rounded-3 bg-body-tertiary p-3 p-md-4 mb-4" onSubmit={e => { e.preventDefault(); void act('save') }}>
        <h4 className="h5">{editing ? 'Edit your experience' : reviews.length ? 'Add to the conversation' : 'Start the conversation'}</h4><p className="text-body-secondary">One review per section. Saving replaces your review for the selected section. Enrollment is self-reported. Your name is hidden from visitors; administrators can identify authors.</p>
        <SemesterPicker semesters={semesters} selected={semester ? [semester] : []} disabled={busy || editing} onChange={values => { setSemester(values[0] ?? ''); setSectionId('') }} />
        {semester && !selectableSections.length && <p role="status">No sections have been imported for this semester yet. Choose another semester or try again after calendar ingestion.</p>}
        <label className="form-label" htmlFor="review-section">Which section did you take?</label><select id="review-section" className="form-select mb-3" required disabled={busy || editing || !semester} value={sectionId} onChange={e => setSectionId(e.target.value)}><option value="">Choose your section</option>{selectableSections.map(section => <option value={section.section_id} key={section.section_id}>{section.section_name} · {section.type} · {section.instructor || 'Instructor unavailable'}</option>)}</select>
        <fieldset className="mb-3" disabled={busy}><legend className="fs-6">Overall experience</legend><div className="d-flex flex-wrap gap-2">{[1,2,3,4,5].map(n => <span key={n}><input className="btn-check" type="radio" name="rating" id={`rating-${n}`} checked={rating === n} onChange={() => setRating(n)} /><label className="btn btn-outline-primary" htmlFor={`rating-${n}`}>{n} / 5</label></span>)}</div></fieldset>
        <label className="form-label" htmlFor="review-body">Your experience</label><textarea ref={editor} id="review-body" className="form-control" rows={5} minLength={20} maxLength={2000} required disabled={busy} value={body} onChange={e => setBody(e.target.value)} aria-describedby="review-help" placeholder="How were the teaching, workload, and support? What would help a future student?" />
        <p id="review-help" className="form-text">{body.trim().length} / 2000 characters · minimum 20. Keep feedback constructive and leave out personal contact details.</p><div className="d-flex gap-2"><button className="btn btn-primary" disabled={busy || !selectableSections.some(section => String(section.section_id) === sectionId) || rating === 0 || body.trim().length < 20}>Save my feedback</button><button type="button" className="btn btn-outline-secondary" disabled={busy} onClick={() => setComposing(false)}>Cancel</button></div>
      </form>}
      {!reviews.length && !composing && <div className="conversation-empty text-center p-5 rounded-3"><h4 className="h5">Every conversation starts with one experience.</h4><p className="text-body-secondary mb-0">Be the first to share what this class was like.</p></div>}
      {reviews.length > 0 && !filteredReviews.length && <p role="status">No feedback in the selected semesters. Choose All semesters to see the full conversation.</p>}
      <div className="d-grid gap-3">{filteredReviews.slice(0, visibleCount).map(review => <article key={review.id} className="card feedback-entry"><div className="card-body p-4"><div className="d-flex flex-wrap justify-content-between gap-2 mb-3"><div><span className="badge text-bg-light border me-2">{review.semester_id}</span><span className="badge text-bg-light border me-2">{review.section_name ? `Section ${review.section_name}` : 'Section not recorded'}</span><span className="fw-semibold">{review.instructor || 'Instructor unavailable'}</span></div><strong className="text-primary">{review.rating} / 5</strong></div><p className="text-break review-body">{review.body}</p><p className="small text-body-secondary">{review.is_mine ? 'Your experience' : 'Student experience'} · {new Date(review.updated_at).toLocaleDateString()}</p>{review.is_mine && <div className="d-flex flex-wrap gap-2"><button className="btn btn-outline-primary btn-sm" disabled={busy} onClick={() => { setEditing(review.section_id !== null); setSemester(review.semester_id); setSectionId(review.section_id === null ? '' : String(review.section_id)); setRating(review.rating); setBody(review.body); setComposing(true); requestAnimationFrame(() => editor.current?.focus()) }}>Edit my review</button><button className="btn btn-outline-danger btn-sm" disabled={busy} onClick={() => setDeleteId(review.id)}>Delete my review</button></div>}</div></article>)}</div>
    </>}
    {filteredReviews.length > visibleCount && <button className="btn btn-outline-primary mt-3" disabled={busy} onClick={() => setVisibleCount(count => count + 20)}>Load more feedback</button>}
    {deleteId !== null && <div className="alert alert-warning mt-3" role="alert"><p>Delete this review?</p><div className="d-flex gap-2"><button className="btn btn-danger" disabled={busy} onClick={() => void act('delete')}>Confirm deletion</button><button className="btn btn-outline-secondary" disabled={busy} onClick={() => setDeleteId(null)}>Cancel</button></div></div>}
  </div>
}
