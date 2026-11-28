import { useEffect, useRef, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { View, Text, TextInput, StyleSheet, ActivityIndicator } from 'react-native'
import { supabase, rpc } from './lib/supabase'
import type { Section, Member, Profile } from './lib/types'
import { Button } from './components/ui'
import ClassFeedback from './components/ClassFeedback'

const samples: Section[] = [
  { section_id: 1, course_id: 1, course_code: 'CS 124', course_name: 'Introduction to Computer Science', semester_id: 'Fall 2026', section_name: 'AL1', type: 'Lecture', location: 'Siebel Center' },
  { section_id: 2, course_id: 1, course_code: 'CS 124', course_name: 'Introduction to Computer Science', semester_id: 'Fall 2026', section_name: 'AYB', type: 'Laboratory', location: 'Computer lab' },
  { section_id: 3, course_id: 2, course_code: 'MATH 241', course_name: 'Calculus III', semester_id: 'Fall 2026', section_name: 'AD1', type: 'Discussion', location: 'Altgeld Hall' },
]
export default function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [page, setPage] = useState<'search' | 'privacy'>('search')
  const [query, setQuery] = useState('')
  const [term, setTerm] = useState('')
  const [sectionFilter, setSectionFilter] = useState('')
  const [kind, setKind] = useState('All')
  const [results, setResults] = useState<Section[]>([])
  const [selected, setSelected] = useState<Section | null>(null)
  const [members, setMembers] = useState<Member[]>([])
  const [profile, setProfile] = useState<Profile | null>(null)
  const [busy, setBusy] = useState(false)
  const [searched, setSearched] = useState(false)
  const [message, setMessage] = useState('')
  const request = useRef(0)
  useEffect(() => {
    if (!supabase) return
    supabase.auth.getSession().then(({ data, error }) => { if (error) setMessage(error.message); setSession(data.session) })
    const { data } = supabase.auth.onAuthStateChange((_event, next) => {
      request.current++; setSession(next); setMembers([]); setSelected(null); setProfile(null); setBusy(false)
    })
    return () => { data.subscription.unsubscribe() }
  }, [])
  async function run(task: () => Promise<void>) {
    const ticket = request.current
    setBusy(true); setMessage('')
    try { await task() } catch (e) { if (ticket === request.current) setMessage(e instanceof Error ? e.message : 'Something went wrong. Please retry.') }
    finally { if (ticket === request.current) setBusy(false) }
  }
  async function search() {
    const ticket = ++request.current
    await run(async () => {
      setSelected(null); setMembers([]); setResults([]); setSearched(true)
      const rows = supabase ? await rpc<Section[]>('directory_search', { search_text: query.trim(), term_text: term.trim(), section_text: sectionFilter.trim(), kind_text: kind === 'All' ? '' : kind }) : samples.filter(s => `${s.course_code} ${s.course_name}`.toLowerCase().includes(query.trim().toLowerCase()) && s.semester_id.toLowerCase().includes(term.toLowerCase()) && s.section_name.toLowerCase().includes(sectionFilter.toLowerCase()) && (kind === 'All' || s.type === kind))
      if (ticket === request.current) setResults(rows)
    })
  }
  async function openSection(section: Section) {
    const ticket = ++request.current
    setSelected(section); setMembers([])
    if (!session || !supabase) return
    await run(async () => {
      const rows = await rpc<Member[]>('directory_members', { selected_section: section.section_id })
      if (ticket === request.current) setMembers(rows)
    })
  }
  async function privacy() {
    const ticket = ++request.current; setSelected(null); setMembers([]); setPage('privacy'); setMessage(''); setBusy(false)
    if (session) await run(async () => { const rows = await rpc<Profile[]>('directory_profile'); if (ticket === request.current) setProfile(rows[0] ?? null) })
  }
  return <main><View style={s.shell}>
    <View style={s.nav}><Text style={s.brand}>SALT + LIGHT <Text style={s.brandSub}> / CLASS CONNECTIONS</Text></Text><View style={s.row}>
      <Button secondary onPress={() => { request.current++; setBusy(false); setPage('search'); setSelected(null); setMembers([]); setMessage('') }}>Find a class</Button>
      <Button secondary onPress={() => void privacy()}>My privacy</Button>
      {session ? <Button onPress={() => void run(async () => { const { error } = await supabase!.auth.signOut(); if (error) throw error })}>Sign out</Button> : <Button disabled={!supabase || busy} onPress={() => void run(async () => { const { error } = await supabase!.auth.signInWithOAuth({ provider: 'google', options: { redirectTo: window.location.origin } }); if (error) throw error })}>Continue with Google</Button>}
    </View></View>
    {!supabase && <View style={s.notice}><Text style={s.body}>Preview mode · Sample classes only. Add your Supabase public configuration to connect real data.</Text></View>}
    {message && <View accessibilityRole="alert" style={s.notice}><Text style={s.body}>{message}</Text></View>}
    {page === 'search' ? <>
      <View style={s.hero}><Text style={s.kicker}>A FAMILIAR FACE IN EVERY CLASS</Text><Text accessibilityRole="header" style={s.title}>Find your class.{'\n'}Connect with your people.</Text><Text style={s.subtitle}>Look up a course, section, or lab to find fellow members learning alongside you.</Text></View>
      {!selected ? <>
        <View style={s.card}><Text accessibilityRole="header" style={s.heading}>Where are you learning?</Text><View style={s.fields}>
          <View style={s.field}><Text style={s.label}>Course code or title</Text><TextInput accessibilityLabel="Course code or title" style={s.input} placeholder="e.g. CS 124 or Calculus" value={query} onChangeText={setQuery} onSubmitEditing={() => void search()} /></View>
          <View style={s.field}><Text style={s.label}>Semester (optional)</Text><TextInput accessibilityLabel="Semester" style={s.input} placeholder="e.g. Fall 2026" value={term} onChangeText={setTerm} /></View>
          <View style={s.field}><Text style={s.label}>Section (optional)</Text><TextInput accessibilityLabel="Section" style={s.input} placeholder="e.g. AL1" value={sectionFilter} onChangeText={setSectionFilter} /></View>
        </View><View style={s.row}>{['All', 'Lecture', 'Laboratory', 'Discussion'].map(k => <Button key={k} secondary={kind !== k} onPress={() => setKind(k)}>{k}</Button>)}</View><Button disabled={busy || query.trim().length < 2} onPress={() => void search()}>Search classes</Button><Text style={s.muted}>Search by class, never by a person’s name. Enter at least two characters.</Text></View>
        {searched && <Text accessibilityRole="header" style={s.heading}>{results.length} matching sections{results.length === 50 ? ' · Refine your search for more' : ''}</Text>}
        {searched && !busy && results.length === 0 && <Text style={s.body}>No sections found. Try another course code or remove a filter.</Text>}
        {results.map(section => <View key={section.section_id} style={s.result}><View style={{ flex: 1, gap: 6 }}><Text style={s.kicker}>{section.course_code} · {section.semester_id}</Text><Text style={s.heading}>{section.course_name}</Text><Text style={s.body}>{section.type} · Section {section.section_name} · {section.location || 'Location not listed'}</Text></View><Button disabled={busy} onPress={() => void openSection(section)}>View section</Button></View>)}
      </> : <View style={s.card}><Button secondary onPress={() => { request.current++; setBusy(false); setSelected(null); setMembers([]) }}>Back to results</Button><Text style={s.kicker}>{selected.course_code} · {selected.semester_id}</Text><Text accessibilityRole="header" style={s.heading}>{selected.course_name}</Text><Text style={s.body}>{selected.type} · Section {selected.section_name}</Text>
        {!session ? <Text style={s.body}>Sign in with Google to see members who share their contact information.</Text> : <><Text style={s.muted}>Only members who have chosen to remain visible appear here.</Text>{!busy && members.length === 0 && !message && <Text style={s.body}>No visible members in this section yet.</Text>}{members.map((member, i) => <View key={i} style={s.person}><Text style={s.heading}>{member.first_name} {member.last_name}</Text><Text selectable style={s.body}>{member.email || 'Email not provided'}</Text><Text selectable style={s.body}>{member.phone_number || 'Phone not provided'}</Text></View>)}</>}
        <ClassFeedback key={`${selected.course_id}-${session?.user.id ?? 'guest'}`} courseId={selected.course_id} signedIn={!!session} />
      </View>}
    </> : <View style={s.card}><Text style={s.kicker}>YOU CONTROL YOUR VISIBILITY</Text><Text accessibilityRole="header" style={s.title}>My privacy</Text><Text style={s.body}>Hide your name, email, and phone from every class list. Your enrollment stays in the database. You can change this choice later.</Text>
      {!session ? <Text style={s.body}>Sign in with the Google email on your membership record to identify yourself.</Text> : <><Text style={s.body}>Signed in as {session.user.email}</Text>{!profile ? <><Text style={s.body}>Link your account using your verified membership email. If it differs, ask an administrator to link your account; entering another person’s name cannot claim their record.</Text><Button disabled={busy} onPress={() => void run(async () => { await rpc('directory_claim'); setProfile((await rpc<Profile[]>('directory_profile'))[0] ?? null) })}>Identify my membership</Button></> : <><Text style={s.heading}>{profile.first_name} {profile.last_name}</Text><Text style={s.body}>Your contact information is {profile.visible ? 'visible to signed-in members' : 'hidden from class lists'}.</Text><Button disabled={busy} onPress={() => void run(async () => { const visible = !profile.visible; await rpc('directory_set_visibility', { show_contact: visible }); setProfile({ ...profile, visible }); setMessage(visible ? 'Your information is visible again.' : 'Your information is now hidden from all class lists.') })}>{profile.visible ? 'Hide my information' : 'Show my information'}</Button></>}</>}
    </View>}
    {busy && <ActivityIndicator accessibilityLabel="Loading" color="#245746" />}
    <View style={s.footer}><Text style={s.muted}>Made for connection. Built around your privacy.</Text><Text style={s.muted}>Contact information is for member connections. Please respect each other’s choices.</Text></View>
  </View></main>
}
const s = StyleSheet.create({
  shell: { maxWidth: 1120, width: '100%', alignSelf: 'center', padding: 24, gap: 22 }, nav: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 20, paddingVertical: 15, borderBottomWidth: 1, borderColor: '#dbe4dd' }, brand: { fontSize: 18, fontWeight: '800', color: '#193f34' }, brandSub: { fontSize: 12, letterSpacing: 1 }, row: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 }, hero: { paddingVertical: 38, gap: 20 }, kicker: { fontSize: 13, letterSpacing: 1.7, fontWeight: '700', color: '#446957' }, title: { fontSize: 44, lineHeight: 50, fontWeight: '700', color: '#183e32', letterSpacing: -1.5 }, subtitle: { fontSize: 19, lineHeight: 29, color: '#53645b', maxWidth: 600 }, card: { backgroundColor: '#fff', borderRadius: 18, borderWidth: 1, borderColor: '#dae4dc', padding: 26, gap: 22 }, fields: { flexDirection: 'row', flexWrap: 'wrap', gap: 18 }, field: { flex: 1, minWidth: 200, gap: 9 }, label: { fontSize: 15, fontWeight: '600', color: '#284c3f' }, input: { borderWidth: 1, borderColor: '#b8cabe', borderRadius: 8, padding: 14, fontSize: 16, backgroundColor: '#fbfdfb' }, heading: { fontSize: 21, fontWeight: '600', color: '#1b4034' }, body: { fontSize: 16, lineHeight: 25, color: '#3c5448' }, muted: { fontSize: 14, lineHeight: 22, color: '#5b6b61' }, result: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 22, padding: 24, backgroundColor: '#fff', borderRadius: 12, borderWidth: 1, borderColor: '#dbe4dd' }, person: { gap: 8, paddingVertical: 18, borderTopWidth: 1, borderColor: '#e1e8e2' }, notice: { padding: 18, borderRadius: 10, backgroundColor: '#edf1d9' }, footer: { gap: 5, paddingVertical: 30, borderTopWidth: 1, borderColor: '#dbe4dd' },
})
