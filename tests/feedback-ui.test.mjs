import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
const server = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
try {
  const { default: FeedbackPage } = await server.ssrLoadModule('/src/components/FeedbackPage.tsx')
  const { InstructorCards } = await server.ssrLoadModule('/src/components/ClassFeedback.tsx')
  test('instructor cards display averages, counts, and honest empty states', () => {
    const html = renderToStaticMarkup(createElement(InstructorCards, { stats: [
      { instructor: 'Professor A', review_count: 25, average_rating: 4.28 },
      { instructor: 'Professor B', review_count: 0, average_rating: null },
      { instructor: 'Professor C', review_count: 2, average_rating: 3 },
    ] }))
    assert.match(html, /4.3/)
    assert.match(html, /25 reviews/)
    assert.match(html, /Start the conversation/)
    assert.match(html, /Early impressions/)
  })
  const { default: SemesterPicker } = await server.ssrLoadModule('/src/components/SemesterPicker.tsx')
  test('semester picker supports searchable multi-term filters and single-term reviews', () => {
    const props = { semesters: ['Fall 2026', 'Spring 2026'], selected: ['Fall 2026'], onChange: () => {} }
    const filter = renderToStaticMarkup(createElement(SemesterPicker, { ...props, multiple: true }))
    assert.match(filter, /role="combobox"/)
    assert.match(filter, /aria-multiselectable="true"/)
    assert.match(filter, /Remove Fall 2026/)
    assert.doesNotMatch(filter, /<details/)
    assert.match(filter, /All semesters/)
    const composer = renderToStaticMarkup(createElement(SemesterPicker, props))
    assert.match(composer, /role="combobox"/)
    assert.match(composer, /value="Fall 2026"/)
    assert.doesNotMatch(composer, /aria-multiselectable="true"/)
    assert.doesNotMatch(composer, /type="checkbox"/)
    assert.match(composer, /When did you take this class/)
  })
  const render = session => renderToStaticMarkup(createElement(FeedbackPage, { session, signIn: createElement('button', null, 'Continue with Google') }))
  test('guests see Google sign-in without course search or review controls', () => {
    const html = render(null)
    assert.match(html, /Sign in to leave feedback/)
    assert.match(html, /Continue with Google/)
    assert.doesNotMatch(html, /id="feedback-course"|Save my feedback/)
  })
  test('a non-Google session still receives the Google gate', () => {
    const html = render({ user: { id: 'email-user', app_metadata: { provider: 'email' } } })
    assert.match(html, /Continue with Google/)
    assert.doesNotMatch(html, /id="feedback-course"/)
  })
  test('a Google session unlocks the course chooser', () => {
    const html = render({ user: { id: 'google-user', app_metadata: { provider: 'google' } } })
    assert.match(html, /id="feedback-course"/)
    assert.match(html, /Choose a class you/)
    assert.doesNotMatch(html, /Sign in to leave feedback/)
  })
} finally {
  await server.close()
}
