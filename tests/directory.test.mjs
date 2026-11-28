import test from 'node:test'
import assert from 'node:assert/strict'
import { createClient } from '@supabase/supabase-js'
import { searchSections, sectionMembers } from '../src/lib/directory.ts'
function client(handler) {
  return createClient('https://example.supabase.co', 'public-test-key', {
    auth: { persistSession: false, autoRefreshToken: false },
    global: { fetch: async (url, options) => handler(new URL(url), options) },
  })
}
const response = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } })
const filters = { query: 'CS 173', term: 'Fall 2026', section: 'AL1', kind: 'Laboratory' }
test('search uses joined tables and normalizes sections without requiring an RPC', async () => {
  const db = client(url => {
    assert.equal(url.pathname, '/rest/v1/section')
    assert.match(url.searchParams.get('select'), /course!inner/)
    assert.match(url.searchParams.get('select'), /enrollment!inner\(member!inner/)
    assert.match(url.searchParams.get('course.or'), /course_code.ilike/)
    assert.equal(url.searchParams.get('course.semester_id'), 'ilike.%Fall 2026%')
    assert.equal(url.searchParams.get('section_name'), 'ilike.%AL1%')
    assert.equal(url.searchParams.get('or'), '(type.ilike.lab,type.ilike.laboratory)')
    return response([{ section_id: 1, course_id: 2, section_name: 'AL1', type: 'lab', location: 'Lab', course: { course_code: 'CS 173', course_name: 'Discrete Structures', semester_id: 'Fall 2026' }, enrollment: [] }])
  })
  const result = await searchSections(db, filters)
  assert.equal(result.sections[0].course_name, 'Discrete Structures')
  assert.equal(result.sections[0].section_id, 1)
  assert.equal(result.hasMore, false)
  assert.equal('enrollment' in result.sections[0], false)
})
test('a 51st matching section triggers an honest refine-search message', async () => {
  const db = client(() => response(Array.from({ length: 51 }, (_, id) => ({ section_id: id, course: {} }))))
  const result = await searchSections(db, filters)
  assert.equal(result.sections.length, 50)
  assert.equal(result.hasMore, true)
})
test('query failures are surfaced instead of appearing as zero results', async () => {
  const db = client(() => response({ message: 'permission denied for table enrollment' }, 403))
  await assert.rejects(searchSections(db, filters), /permission denied/)
  await assert.rejects(sectionMembers(db, 1), /permission denied/)
})
test('short queries do not call the API', async () => {
  const db = client(() => { throw new Error('Unexpected request') })
  assert.deepEqual(await searchSections(db, { ...filters, query: ' ' }), { sections: [], hasMore: false })
})
test('rosters fetch every page through the enrollment/member join', async () => {
  let calls = 0
  const db = client(url => {
    assert.equal(url.pathname, '/rest/v1/enrollment')
    assert.equal(url.searchParams.get('section_id'), 'eq.7')
    assert.match(url.searchParams.get('select'), /member!inner/)
    assert.equal(Number(url.searchParams.get('offset')), calls * 500)
    const length = calls++ === 0 ? 500 : 1
    return response(Array.from({ length }, (_, id) => ({ member_id: id, member: { first_name: 'Test', last_name: 'Member', email: null, phone_number: null } })))
  })
  assert.equal((await sectionMembers(db, 7)).length, 501)
  assert.equal(calls, 2)
})
