import type { SupabaseClient } from '@supabase/supabase-js'
import type { Member, Section } from './types'
export type SearchFilters = { query: string; term: string; section: string; kind: string }
// Escape LIKE wildcards; JSON quoting below also protects PostgREST OR syntax.
export function containsPattern(value: string) {
  return `%${value.trim().replace(/[\\%_]/g, '\\$&').replace(/\*/g, '\\%')}%`
}
export function sectionSearch(db: SupabaseClient, filters: SearchFilters) {
  const pattern = JSON.stringify(containsPattern(filters.query))
  let query = db.from('section').select(`
    section_id, course_id, section_name, type, location,
    course!inner(course_code, course_name, semester_id),
    enrollment!inner(member!inner(unique_id))
  `).or(`course_code.ilike.${pattern},course_name.ilike.${pattern}`, { referencedTable: 'course' })
  if (filters.term.trim()) query = query.ilike('course.semester_id', containsPattern(filters.term))
  if (filters.section.trim()) query = query.ilike('section_name', containsPattern(filters.section))
  if (filters.kind !== 'All') {
    const types = filters.kind === 'Laboratory' ? ['lab', 'laboratory'] : [filters.kind.toLowerCase()]
    query = query.or(types.map(type => `type.ilike.${type}`).join(','))
  }
  return query.order('section_id').limit(51)
}
export async function searchSections(db: SupabaseClient, filters: SearchFilters) {
  if (filters.query.trim().length < 2) return { sections: [], hasMore: false }
  const { data, error } = await sectionSearch(db, filters)
  if (error) throw new Error(`Could not search classes: ${error.message}`)
  const sections: Section[] = (data ?? []).slice(0, 50).map(row => {
    // PostgREST returns a to-one object when the course foreign key is present.
    const course = row.course as unknown as Pick<Section, 'course_code' | 'course_name' | 'semester_id'>
    return { section_id: row.section_id, course_id: row.course_id, section_name: row.section_name, type: row.type, location: row.location, ...course }
  })
  return { sections, hasMore: (data?.length ?? 0) > 50 }
}
export async function sectionMembers(db: SupabaseClient, sectionId: number): Promise<Member[]> {
  const members: Member[] = []
  // Page through the roster so the API's row limit cannot silently truncate it.
  for (let offset = 0; ; offset += 500) {
    const { data, error } = await db.from('enrollment')
      .select('member_id,member!inner(first_name,last_name,email,phone_number)')
      .eq('section_id', sectionId).order('member_id').range(offset, offset + 499)
    if (error) throw new Error(`Could not load this section: ${error.message}`)
    members.push(...(data ?? []).map(row => row.member as unknown as Member))
    if (!data?.length || data.length < 500) break
  }
  return members.sort((a, b) => `${a.last_name} ${a.first_name}`.localeCompare(`${b.last_name} ${b.first_name}`))
}
