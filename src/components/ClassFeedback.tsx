import { useEffect, useRef, useState } from 'react'
import { View, Text, TextInput, StyleSheet } from 'react-native'
import { Button } from './ui'
import { rpc } from '../lib/supabase'
type Review = { id: number; rating: number; body: string; updated_at: string; is_mine: boolean }
export default function ClassFeedback({ courseId, signedIn }: { courseId: number; signedIn: boolean }) {
  const [reviews, setReviews] = useState<Review[]>([])
  const [eligible, setEligible] = useState(false)
  const [rating, setRating] = useState(0)
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(signedIn)
  const [message, setMessage] = useState('')
  const [more, setMore] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const lifecycle = useRef<AbortController | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    lifecycle.current = controller
    if (signedIn) {
      Promise.all([rpc<Review[]>('feedback_list', { selected_course: courseId }), rpc<boolean>('feedback_eligible', { selected_course: courseId })])
        .then(([rows, allowed]) => { if (!controller.signal.aborted) { setReviews(rows); setMore(rows.length === 20); setEligible(allowed) } })
        .catch((e: Error) => { if (!controller.signal.aborted) setMessage(`Feedback unavailable: ${e.message}`) })
        .finally(() => { if (!controller.signal.aborted) setBusy(false) })
    }
    return () => controller.abort()
  }, [courseId, signedIn])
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
  return <View style={s.panel}><Text style={s.badge}>CLASS FEEDBACK · PROTOTYPE</Text><Text accessibilityRole="header" style={s.heading}>What’s it like to take this class?</Text><Text style={s.text}>Experiences from this course offering, across all sections. Reviews display without names. Administrators can identify authors.</Text>
    {!signedIn ? <Text style={s.text}>Sign in and identify your membership to read or write feedback.</Text> : <>
      {message && <Text accessibilityRole="alert" style={s.text}>{message}</Text>}
      {busy && <Text accessibilityLiveRegion="polite" style={s.text}>Loading feedback…</Text>}
      {!busy && !message && reviews.length === 0 && <Text style={s.text}>No feedback yet. Help the next person know what to expect.</Text>}
      {reviews.map(review => <View key={review.id} style={s.review}><Text style={s.badge}>{review.rating} / 5 · {review.is_mine ? 'Your review' : 'Member review'} · {new Date(review.updated_at).toLocaleDateString()}</Text><Text selectable style={s.text}>{review.body}</Text>{review.is_mine && <View style={s.row}><Button secondary disabled={busy} onPress={() => { setRating(review.rating); setBody(review.body); setMessage('Your review is loaded in the form below.') }}>Edit my review</Button><Button secondary disabled={busy} onPress={() => setConfirmDelete(true)}>Delete my review</Button></View>}</View>)}
      {more && <Button secondary disabled={busy} onPress={() => void act('more')}>Load more feedback</Button>}
      {confirmDelete && <View style={s.review}><Text style={s.text}>Delete your review for this course?</Text><View style={s.row}><Button disabled={busy} onPress={() => void act('delete')}>Confirm deletion</Button><Button secondary disabled={busy} onPress={() => setConfirmDelete(false)}>Cancel</Button></View></View>}
      {eligible ? <View style={s.form}><Text accessibilityRole="header" style={s.heading}>Share your experience</Text><Text style={s.text}>Your membership has a recorded enrollment in this past course. Saving replaces any previous review you wrote for this offering.</Text><Text style={s.text}>Overall rating</Text><View style={s.row}>{[1, 2, 3, 4, 5].map(n => <Button key={n} secondary={n !== rating} disabled={busy} onPress={() => setRating(n)}>{`${n} / 5`}</Button>)}</View><TextInput accessibilityLabel="Class feedback" multiline maxLength={2000} value={body} onChangeText={setBody} style={s.input} placeholder="What helped you learn? What would you tell a future student?" /><Text style={s.text}>{body.trim().length} / 2000 characters · minimum 20. Do not include names or contact information.</Text><Button disabled={busy || rating === 0 || body.trim().length < 20} onPress={() => void act('save')}>Save my feedback</Button></View> : !busy && <Text style={s.text}>Writing feedback requires a linked membership and a recorded enrollment in a semester that has ended. Find a past course using the semester search filter.</Text>}
    </>}
  </View>
}
const s = StyleSheet.create({ panel: { gap: 18, paddingTop: 28, borderTopWidth: 1, borderColor: '#dbe4dd' }, heading: { fontSize: 23, fontWeight: '600', color: '#1b4034' }, badge: { fontSize: 13, fontWeight: '700', letterSpacing: 1, color: '#446957' }, text: { fontSize: 16, lineHeight: 25, color: '#3c5448' }, review: { backgroundColor: '#f3f7f3', padding: 20, borderRadius: 10, gap: 14 }, row: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 }, form: { gap: 16, paddingTop: 20 }, input: { minHeight: 140, padding: 16, borderWidth: 1, borderColor: '#b8cabe', borderRadius: 8, fontSize: 16, textAlignVertical: 'top' } })
