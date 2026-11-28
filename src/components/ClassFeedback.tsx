import { useEffect, useRef, useState } from 'react'
import { rpc } from '../lib/supabase'
type Review = { id: number; rating: number; body: string; updated_at: string; is_mine: boolean }
export default function ClassFeedback({ courseId }: { courseId: number }) {
  const [reviews, setReviews] = useState<Review[]>([])
  const [rating, setRating] = useState(0)
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(true)
  const [ready, setReady] = useState(false)
  const [message, setMessage] = useState('')
  const [more, setMore] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const lifecycle = useRef<AbortController | null>(null)
  const editor = useRef<HTMLTextAreaElement>(null)
  useEffect(() => {
    const controller = new AbortController()
    lifecycle.current = controller
    rpc<Review[]>('feedback_list', { selected_course: courseId })
      .then(rows => { if (!controller.signal.aborted) { setReviews(rows); setMore(rows.length === 20); setReady(true) } })
      .catch((e: Error) => { if (!controller.signal.aborted) setMessage(e.message.includes('schema cache') ? 'Feedback is not enabled yet. Please ask an administrator to finish setting it up.' : `Feedback unavailable: ${e.message}`) })
      .finally(() => { if (!controller.signal.aborted) setBusy(false) })
    return () => controller.abort()
  }, [courseId])
  async function act(action: 'save' | 'delete' | 'more') {
    const controller = lifecycle.current!
    setBusy(true); setMessage('')
    try {
      if (action === 'save') await rpc('feedback_save', { selected_course: courseId, stars: rating, review_text: body.trim() })
      if (action === 'delete') await rpc('feedback_delete', { selected_course: courseId })
      const rows = await rpc<Review[]>('feedback_list', { selected_course: courseId, page_offset: action === 'more' ? reviews.length : 0 })
      if (controller.signal.aborted) return
      setReviews(action === 'more' ? [...reviews, ...rows.filter(row => !reviews.some(old => old.id === row.id))] : rows)
      setMore(rows.length === 20); setConfirmDelete(false)
      if (action !== 'more') { setBody(''); setRating(0); setMessage(action === 'save' ? 'Your feedback was saved.' : 'Your feedback was deleted.') }
    } catch (e) { if (!controller.signal.aborted) setMessage(e instanceof Error ? e.message : 'Unable to update feedback. Please retry.') }
    finally { if (!controller.signal.aborted) setBusy(false) }
  }
  return <div>
    {message && <div role="alert" className="alert alert-info">{message}</div>}
    {busy && <div role="status" className="text-primary mb-3"><span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />Loading feedback…</div>}
    {ready && <form className="border rounded-3 bg-body-tertiary p-3 p-md-4 mb-4" onSubmit={e => { e.preventDefault(); void act('save') }}>
      <h3 className="h5">Share your experience</h3><p className="text-body-secondary">One review per course offering. Saving replaces your previous review. Reviews display without names; administrators can identify authors.</p>
      <fieldset className="mb-3" disabled={busy}><legend className="fs-6">Overall rating</legend><div className="d-flex flex-wrap gap-2">{[1,2,3,4,5].map(n => <span key={n}><input className="btn-check" type="radio" name="rating" id={`rating-${n}`} checked={rating === n} onChange={() => setRating(n)} /><label className="btn btn-outline-primary" htmlFor={`rating-${n}`}>{n} / 5</label></span>)}</div></fieldset>
      <label className="form-label" htmlFor="review-body">Your feedback</label><textarea ref={editor} id="review-body" className="form-control" rows={5} minLength={20} maxLength={2000} required disabled={busy} value={body} onChange={e => setBody(e.target.value)} aria-describedby="review-help" placeholder="What helped you learn? What would you tell a future student?" />
      <p id="review-help" className="form-text">{body.trim().length} / 2000 characters · minimum 20. Don’t include names or contact details.</p><button className="btn btn-primary" disabled={busy || rating === 0 || body.trim().length < 20}>Save my feedback</button>
    </form>}
    {ready && <><h3 className="h5 mb-3">Class experiences</h3>{!busy && reviews.length === 0 && <p className="text-body-secondary">No feedback yet. Be the first to share your experience.</p>}<div className="list-group member-list overflow-hidden rounded-3">{reviews.map(review => <article key={review.id} className="list-group-item p-3 p-md-4"><p className="fw-semibold text-primary">{review.rating} / 5 · {review.is_mine ? 'Your review' : 'Member review'} <span className="fw-normal text-body-secondary">· {new Date(review.updated_at).toLocaleDateString()}</span></p><p className="text-break review-body">{review.body}</p>{review.is_mine && <div className="d-flex flex-wrap gap-2"><button className="btn btn-outline-primary btn-sm" disabled={busy} onClick={() => { setRating(review.rating); setBody(review.body); editor.current?.focus() }}>Edit my review</button><button className="btn btn-outline-danger btn-sm" disabled={busy} onClick={() => setConfirmDelete(true)}>Delete my review</button></div>}</article>)}</div></>}
    {more && <button className="btn btn-outline-primary mt-3" disabled={busy} onClick={() => void act('more')}>Load more feedback</button>}
    {confirmDelete && <div className="alert alert-warning mt-3" role="alert"><p>Delete your review for this course?</p><div className="d-flex gap-2"><button className="btn btn-danger" disabled={busy} onClick={() => void act('delete')}>Confirm deletion</button><button className="btn btn-outline-secondary" disabled={busy} onClick={() => setConfirmDelete(false)}>Cancel</button></div></div>}
  </div>
}
