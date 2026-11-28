import test from 'node:test'
import assert from 'node:assert/strict'
import { createServer } from 'vite'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
const server = await createServer({ server: { middlewareMode: true, hmr: false, ws: false }, appType: 'custom' })
try {
  const { default: FeedbackPage } = await server.ssrLoadModule('/src/components/FeedbackPage.tsx')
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
