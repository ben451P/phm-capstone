import { useEffect, useRef, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { supabase, rpc } from './lib/supabase'
import { searchSections, sectionMembers } from './lib/directory'
import type { Section, Member, Profile } from './lib/types'
import FeedbackPage from './components/FeedbackPage'

const samples: Section[] = [
  { section_id: 1, course_id: 1, course_code: 'CS 124', course_name: 'Introduction to Computer Science', semester_id: 'Fall 2026', section_name: 'AL1', type: 'Lecture', location: 'Siebel Center' },
  { section_id: 2, course_id: 1, course_code: 'CS 124', course_name: 'Introduction to Computer Science', semester_id: 'Fall 2026', section_name: 'AYB', type: 'Laboratory', location: 'Computer lab' },
  { section_id: 3, course_id: 2, course_code: 'MATH 241', course_name: 'Calculus III', semester_id: 'Fall 2026', section_name: 'AD1', type: 'Discussion', location: 'Altgeld Hall' },
]
export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [page, setPage] = useState<'search' | 'privacy' | 'feedback'>(() => {
    try { return sessionStorage.getItem('phm:return-page') === 'feedback' ? 'feedback' : 'search' } catch { return 'search' }
  })
  const [query, setQuery] = useState('')
  const [term, setTerm] = useState('')
  const [sectionFilter, setSectionFilter] = useState('')
  const [kind, setKind] = useState('All')
  const [results, setResults] = useState<Section[]>([])
  const [hasMore, setHasMore] = useState(false)
  const [selected, setSelected] = useState<Section | null>(null)
  const [members, setMembers] = useState<Member[]>([])
  const [profile, setProfile] = useState<Profile | null>(null)
  const [busy, setBusy] = useState(false)
  const [searched, setSearched] = useState(false)
  const [message, setMessage] = useState('')
  const request = useRef(0)
  useEffect(() => {
    try { sessionStorage.removeItem('phm:return-page') } catch { /* Storage may be disabled. */ }
    if (!supabase) return
    const { data } = supabase.auth.onAuthStateChange((event, next) => {
      setSession(next)
      if (event === 'SIGNED_IN' || event === 'SIGNED_OUT') {
        request.current++; setProfile(null); setBusy(false)
      }
    })
    return () => data.subscription.unsubscribe()
  }, [])
  async function run(task: (ticket: number) => Promise<void>) {
    const ticket = ++request.current
    setBusy(true); setMessage('')
    try { await task(ticket) } catch (e) { if (ticket === request.current) setMessage(e instanceof Error ? e.message : 'Something went wrong. Please retry.') }
    finally { if (ticket === request.current) setBusy(false) }
  }
  function navigate(next: 'search' | 'privacy' | 'feedback') {
    request.current++; setPage(next); setSelected(null); setMembers([]); setProfile(null); setBusy(false); setMessage('')
    if (next === 'privacy' && session) void loadProfile()
  }
  async function loadProfile() {
    await run(async ticket => {
      const rows = await rpc<Profile[]>('directory_profile')
      if (ticket === request.current) setProfile(rows[0] ?? null)
    })
  }
  async function search() {
    if (query.trim().length < 2) return
    await run(async ticket => {
      setSelected(null); setMembers([]); setResults([]); setSearched(false); setHasMore(false)
      const result = supabase ? await searchSections(supabase, { query, term, section: sectionFilter, kind }) : {
        sections: samples.filter(s => `${s.course_code} ${s.course_name}`.toLowerCase().includes(query.trim().toLowerCase()) && s.semester_id.toLowerCase().includes(term.trim().toLowerCase()) && s.section_name.toLowerCase().includes(sectionFilter.trim().toLowerCase()) && (kind === 'All' || s.type === kind)), hasMore: false,
      }
      if (ticket === request.current) { setResults(result.sections); setHasMore(result.hasMore); setSearched(true) }
    })
  }
  async function openSection(section: Section) {
    setSelected(section); setMembers([])
    await run(async ticket => {
      const rows = supabase ? await sectionMembers(supabase, section.section_id) : []
      if (ticket === request.current) setMembers(rows)
    })
  }
  const googleButton = <button className="btn btn-primary" disabled={!supabase || busy} onClick={() => void run(async () => {
    try {
      if (page === 'feedback') sessionStorage.setItem('phm:return-page', 'feedback')
      else sessionStorage.removeItem('phm:return-page')
    } catch { /* Sign-in still works when browser storage is disabled. */ }
    const { error } = await supabase!.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: window.location.origin } })
    if (error) throw error
  })}>Continue with Google</button>
  const pageTitle = page === 'feedback' ? 'Class feedback' : page === 'privacy' ? 'My privacy' : selected ? `${selected.course_code} · ${selected.section_name}` : 'Find a class'
  return <div className="min-vh-100 d-flex flex-column">
    <a className="visually-hidden-focusable position-absolute bg-white p-3" href="#main">Skip to content</a>
    <header className="bg-white border-bottom">
      <div className="container py-3 d-flex flex-wrap align-items-center justify-content-between gap-3">
        <a href="#" className="d-flex align-items-center gap-3 text-decoration-none" onClick={e => { e.preventDefault(); navigate('search') }} aria-label="PHM Class Connections home">
          <span className="brand-mark rounded-3 px-3 py-2 fw-bold fs-4" aria-hidden="true">ΨΗΜ</span>
          <span><span className="d-block fw-bold text-primary">PSI ETA MU</span><span className="small text-body-secondary">Class Connections · UIUC</span></span>
        </a>
        <nav className="nav nav-pills gap-2" aria-label="Main navigation">
          <button className={`nav-link${page === 'search' ? ' active' : ''}`} aria-current={page === 'search' ? 'page' : undefined} onClick={() => navigate('search')}>Find a class</button>
          <button className={`nav-link${page === 'feedback' ? ' active' : ''}`} aria-current={page === 'feedback' ? 'page' : undefined} onClick={() => navigate('feedback')}>Feedback</button>
          <button className={`nav-link${page === 'privacy' ? ' active' : ''}`} aria-current={page === 'privacy' ? 'page' : undefined} onClick={() => navigate('privacy')}>My privacy</button>
        </nav>
        {session ? <button className="btn btn-outline-primary" disabled={busy} onClick={() => void run(async () => { const { error } = await supabase!.auth.signOut(); if (error) throw error; setProfile(null) })}>Sign out</button> : googleButton}
      </div>
    </header>
    <main id="main" className="container py-4 py-md-5 flex-grow-1">
      <nav aria-label="Breadcrumb"><ol className="breadcrumb small mb-4"><li className="breadcrumb-item">PHM</li>{selected && <li className="breadcrumb-item"><button className="btn btn-link p-0 align-baseline small" onClick={() => { request.current++; setBusy(false); setSelected(null); setMembers([]); setMessage('') }}>Find a class</button></li>}<li className="breadcrumb-item active" aria-current="page">{pageTitle}</li></ol></nav>
      {!supabase && <div className="alert alert-secondary">Preview mode — sample classes only. Connect Supabase to use live data.</div>}
      {message && <div className="alert alert-info d-flex justify-content-between gap-3" role="alert"><span>{message}</span><button className="btn-close flex-shrink-0" aria-label="Dismiss message" onClick={() => setMessage('')} /></div>}
      {page === 'feedback' ? <FeedbackPage session={session} signIn={googleButton} /> : page === 'search' ? selected ? <>
        <div className="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-4"><div><p className="text-primary fw-semibold mb-2">{selected.course_code} <span className="text-body-secondary fw-normal">/ {selected.semester_id}</span></p><h1 className="h2 fw-bold">{selected.course_name}</h1><p className="text-body-secondary mb-0"><span className="text-capitalize">{selected.type}</span> · Section {selected.section_name} · {selected.location || 'Location not listed'}</p></div><button className="btn btn-outline-primary" onClick={() => { request.current++; setSelected(null); setMembers([]); setBusy(false); setMessage('') }}>Back to results</button></div>
        <section className="card border-0 shadow-sm" aria-labelledby="roster-title"><div className="card-body p-4"><h2 id="roster-title" className="h5">Members in this section {!busy && <span className="badge text-bg-light border ms-2">{members.length}</span>}</h2><p className="text-body-secondary">Contact details are public for members who have not opted out.</p>
          {!busy && !message && members.length === 0 && <p className="mb-0">No visible members found in this section.</p>}
          <div className="list-group member-list border rounded-3 overflow-hidden">{members.map((member, i) => <article className="list-group-item border-0 border-bottom px-3 px-md-4 py-3" key={i}><h3 className="h6 fw-bold">{member.first_name} {member.last_name}</h3><div className="row g-2 text-break"><div className="col-md-7">{member.email ? <a href={`mailto:${member.email}`}>{member.email}</a> : <span className="text-body-secondary">Email not provided</span>}</div><div className="col-md-5">{member.phone_number ? <a href={`tel:${member.phone_number.replace(/[^+\d]/g, '')}`}>{member.phone_number}</a> : <span className="text-body-secondary">Phone not provided</span>}</div></div></article>)}</div>
        </div></section>
      </> : <>
        <div className="mb-4 mb-md-5"><p className="text-primary fw-semibold mb-2">BETTER TOGETHER</p><h1 className="display-5 fw-bold">Your classes. Your community.</h1><p className="lead text-body-secondary mb-0">Find PHM members in your lectures, discussions, and labs.</p></div>
        <section className="card border-0 shadow-sm mb-4" aria-labelledby="search-title"><div className="card-body p-4">
          <h2 id="search-title" className="h5 mb-4">Find a class</h2>
          <form onSubmit={e => { e.preventDefault(); void search() }}>
            <div className="row g-3 mb-3"><div className="col-md-6"><label className="form-label" htmlFor="course">Course code or title</label><input id="course" className="form-control" placeholder="e.g. CS 173 or Calculus" value={query} onChange={e => setQuery(e.target.value)} minLength={2} maxLength={100} required /></div><div className="col-md-3"><label className="form-label" htmlFor="semester">Semester <span className="text-body-secondary small">(optional)</span></label><input id="semester" className="form-control" placeholder="e.g. Fall 2026" value={term} onChange={e => setTerm(e.target.value)} /></div><div className="col-md-3"><label className="form-label" htmlFor="section">Section <span className="text-body-secondary small">(optional)</span></label><input id="section" className="form-control" placeholder="e.g. AL1" value={sectionFilter} onChange={e => setSectionFilter(e.target.value)} /></div></div>
            <fieldset className="mb-4"><legend className="fs-6 mb-2">Class type</legend><div className="d-flex flex-wrap gap-2">{['All', 'Lecture', 'Laboratory', 'Discussion'].map(k => <span key={k}><input type="radio" className="btn-check" name="kind" id={`kind-${k}`} checked={kind === k} onChange={() => setKind(k)} /><label className="btn btn-outline-primary btn-sm" htmlFor={`kind-${k}`}>{k}</label></span>)}</div></fieldset>
            <div className="d-flex flex-wrap gap-3 align-items-center"><button className="btn btn-primary px-4" disabled={busy || query.trim().length < 2} type="submit">{busy ? <><span className="spinner-border spinner-border-sm me-2" aria-hidden="true" />Searching…</> : 'Search classes'}</button><span className="small text-body-secondary">Search by class, not by a member’s name.</span></div>
          </form>
        </div></section>
        {searched && <section aria-labelledby="results-title"><div className="d-flex justify-content-between align-items-center mb-3"><h2 id="results-title" className="h5 mb-0">Matching sections</h2><span className="text-body-secondary small" role="status">{results.length}{hasMore ? '+' : ''} found</span></div>{hasMore && <p className="text-body-secondary">Showing 50 sections. Add a semester or section to narrow your search.</p>}{results.length === 0 && <div className="card border-0 p-4"><h3 className="h6">No matching sections with visible members</h3><p className="mb-0 text-body-secondary">Try another course code or remove a filter.</p></div>}<div className="row g-3">{results.map(section => <div key={section.section_id} className="col-12"><article className="card section-card border-0 shadow-sm"><div className="card-body p-4 d-flex flex-wrap justify-content-between align-items-center gap-3"><div><div className="d-flex flex-wrap align-items-center gap-2 mb-2"><span className="fw-bold text-primary">{section.course_code}</span><span className="badge text-bg-light border fw-normal">{section.semester_id}</span><span className="badge text-bg-light border fw-normal text-capitalize">{section.type}</span></div><h3 className="h5 mb-2">{section.course_name}</h3><p className="text-body-secondary small mb-0">Section {section.section_name} · {section.location || 'Location not listed'}</p></div><button className="btn btn-outline-primary stretched-link" disabled={busy} onClick={() => void openSection(section)}>View section<span className="visually-hidden"> {section.course_code} {section.section_name}</span></button></div></article></div>)}</div></section>}
      </> : <>
        <div className="mb-4"><p className="text-primary fw-semibold mb-2">YOUR INFORMATION, YOUR CHOICE</p><h1 className="display-6 fw-bold">My privacy</h1><p className="text-body-secondary">Manage whether your name and contact details appear in the directory.</p></div>
        <section className="card border-0 shadow-sm"><div className="card-body p-4"><h2 className="h5 mb-3">Directory visibility</h2><p>Hiding your information removes your name, email, and phone from public member lists. Your enrollment stays in the database.</p>
          {!session ? <><p className="text-body-secondary">Use the Google email on your membership record to manage your visibility.</p>{googleButton}</> : <><p className="text-body-secondary">Signed in as <strong>{session.user.email}</strong></p>{!profile ? <><p>No matching profile loaded. Your Google email must match your membership email.</p><button className="btn btn-outline-primary" disabled={busy} onClick={() => void loadProfile()}>Load my privacy settings</button></> : <><div className="border rounded-3 p-3 mb-3"><p className="fw-semibold mb-2">{profile.first_name} {profile.last_name}</p><span className={`badge ${profile.visible ? 'text-bg-light border' : 'text-bg-secondary'}`}>{profile.visible ? 'Publicly visible' : 'Hidden from the directory'}</span></div><button className="btn btn-primary" disabled={busy} onClick={() => void run(async ticket => { const visible = !profile.visible; await rpc('directory_set_visibility', { show_contact: visible }); if (ticket === request.current) { setProfile({ ...profile, visible }); setMessage(visible ? 'Your information is visible again.' : 'Your information is now hidden from public member lists.') } })}>{profile.visible ? 'Hide my information' : 'Show my information'}</button></>}</>}
        </div></section>
      </>}
      {busy && (selected || page === 'privacy') && <div className="d-flex align-items-center gap-2 text-primary py-4" role="status"><span className="spinner-border spinner-border-sm" aria-hidden="true" />Loading…</div>}
    </main>
    <footer className="container py-4 border-top d-flex flex-wrap justify-content-between gap-2 small text-body-secondary"><span>Psi Eta Mu · University of Illinois Urbana-Champaign</span><span>Connect with care. Respect each other’s privacy.</span></footer>
  </div>
}
