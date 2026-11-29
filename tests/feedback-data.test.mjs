import test from 'node:test'
import assert from 'node:assert/strict'
import { createClient } from '@supabase/supabase-js'
import { searchFeedbackCourses, loadFeedbackCatalog, loadCourseReviews, instructorStats } from '../src/lib/feedback.ts'
const response = data => new Response(JSON.stringify(data), { headers: { 'Content-Type': 'application/json' } })
function client(handler) {
  return createClient('https://example.supabase.co', 'test-key', { auth: { persistSession: false, autoRefreshToken: false }, global: { fetch: async (url, options) => handler(new URL(url), options) } })
}
test('course search groups repeated semesters and exhausts catalog pages', async () => {
  let calls = 0
  const db = client(url => {
    assert.equal(url.pathname, '/rest/v1/course')
    assert.equal(Number(url.searchParams.get('offset')), calls * 500)
    assert.match(url.searchParams.get('or'), /course_code.ilike/)
    return response(calls++ === 0 ? Array.from({ length: 500 }, (_, n) => ({ course_id: 501 - n, course_code: 'CS 173', course_name: 'Discrete Structures' })) : [{ course_id: 1, course_code: 'CS 173', course_name: 'Old title' }, { course_id: 0, course_code: 'CS 173A', course_name: 'Another class' }])
  })
  assert.deepEqual(await searchFeedbackCourses(db, 'CS 173'), [{ course_code: 'CS 173', course_name: 'Discrete Structures' }, { course_code: 'CS 173A', course_name: 'Another class' }])
  assert.equal(calls, 2)
})
test('selected course joins semesters and fetches all sections across offerings', async () => {
  let sectionCalls = 0
  const db = client(url => {
    if (url.pathname.endsWith('/course')) {
      assert.equal(url.searchParams.get('course_code'), 'eq.CS 173')
      assert.match(url.searchParams.get('select'), /semester!inner/)
      return response([{ course_id: 1, semester_id: 'Fall 2025', semester: { year: 2025, start_date: '2025-08-20' } }, { course_id: 2, semester_id: 'Spring 2026', semester: { year: 2026, start_date: '2026-01-20' } }])
    }
    assert.equal(url.pathname, '/rest/v1/section')
    assert.equal(url.searchParams.get('course.course_code'), 'eq.CS 173')
    assert.match(url.searchParams.get('select'), /course!inner/)
    assert.equal(Number(url.searchParams.get('offset')), sectionCalls * 500)
    return response(sectionCalls++ === 0 ? Array.from({ length: 500 }, (_, n) => ({ section_id: n, course_id: 1, instructor: 'Professor A' })) : [{ section_id: 500, course_id: 2, instructor: 'Professor B' }])
  })
  const catalog = await loadFeedbackCatalog(db, 'CS 173')
  assert.deepEqual(catalog.offerings.map(row => row.course_id), [2, 1])
  assert.equal(catalog.sections.length, 501)
  assert.equal(catalog.sections.filter(row => row.course_id === 2).length, 1)
})
test('reviews join semester metadata, paginate each offering, and sort together', async () => {
  const db = client((url, options) => {
    assert.equal(url.pathname, '/rest/v1/rpc/feedback_list')
    const { selected_course, page_offset } = JSON.parse(options.body)
    const make = (id, updated_at) => ({ id, section_id: selected_course, instructor: 'Professor A', rating: selected_course === 1 ? 5 : 1, updated_at })
    if (selected_course === 2) return response([make(22, '2026-02-01')])
    return response(page_offset === 0 ? Array.from({ length: 20 }, (_, n) => make(n + 1, '2025-09-01')) : [make(21, '2025-08-01')])
  })
  const rows = await loadCourseReviews(db, [{ course_id: 1, semester_id: 'Fall 2025' }, { course_id: 2, semester_id: 'Spring 2026' }])
  assert.equal(rows.length, 22)
  assert.equal(rows[0].semester_id, 'Spring 2026')
  assert.equal(rows[21].semester_id, 'Fall 2025')
  const stats = instructorStats([{ instructor: 'Professor A' }, { instructor: 'Professor B' }], rows)
  assert.equal(stats[0].review_count, 22)
  assert.equal(stats[0].average_rating, 106 / 22)
  assert.equal(stats[1].average_rating, null)
})
test('legacy reviews remain in the stream but not instructor averages', () => {
  assert.deepEqual(instructorStats([{ instructor: 'Professor A' }], [{ section_id: null, instructor: 'Professor A', rating: 1 }]), [{ instructor: 'Professor A', review_count: 0, average_rating: null }])
})
test('lookup failures are surfaced instead of yielding partial course history', async () => {
  const db = client(() => new Response(JSON.stringify({ message: 'Database unavailable' }), { status: 503 }))
  await assert.rejects(loadFeedbackCatalog(db, 'CS 173'), /Database unavailable/)
  await assert.rejects(loadCourseReviews(db, [{ course_id: 1 }]), /Database unavailable/)
})
