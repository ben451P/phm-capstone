import type { SupabaseClient } from '@supabase/supabase-js'
import { containsPattern } from './directory.ts'
export type CourseGroup = { course_code: string; course_name: string }
export type Offering = { course_id: number; semester_id: string; semester: { start_date: string | null; year: number; season: string } }
export type FeedbackSection = { section_id: number; course_id: number; section_name: string; type: string; instructor: string | null }
export type Review = { id: number; rating: number; body: string; updated_at: string; is_mine: boolean; section_id: number | null; section_name: string | null; instructor: string | null; course_id: number; semester_id: string }
export type Stat = { instructor: string; review_count: number; average_rating: number | null }
export async function searchFeedbackCourses(db: SupabaseClient, text: string): Promise<CourseGroup[]> {
  if (text.trim().length < 2) return []
  const groups = new Map<string, CourseGroup>()
  const pattern = JSON.stringify(containsPattern(text))
  for (let offset = 0; ; offset += 500) {
    const { data, error } = await db.from('course').select('course_id,course_code,course_name')
      .or(`course_code.ilike.${pattern},course_name.ilike.${pattern}`).order('course_id', { ascending: false }).range(offset, offset + 499)
    if (error) throw new Error(error.message)
    for (const row of data ?? []) if (!groups.has(row.course_code)) groups.set(row.course_code, { course_code: row.course_code, course_name: row.course_name })
    if (!data || data.length < 500) break
  }
  return [...groups.values()].sort((a, b) => a.course_code.localeCompare(b.course_code))
}
export async function loadFeedbackCatalog(db: SupabaseClient, code: string) {
  const offerings: Offering[] = []
  const sections: FeedbackSection[] = []
  // Separate paged joined queries avoid truncating an embedded sections collection.
  for (let offset = 0; ; offset += 500) {
    const { data, error } = await db.from('course').select('course_id,semester_id,semester!inner(start_date,year,season)')
      .eq('course_code', code).order('course_id').range(offset, offset + 499)
    if (error) throw new Error(error.message)
    offerings.push(...(data ?? []) as unknown as Offering[])
    if (!data || data.length < 500) break
  }
  for (let offset = 0; ; offset += 500) {
    const { data, error } = await db.from('section').select('section_id,course_id,section_name,type,instructor,course!inner(course_code)')
      .eq('course.course_code', code).order('section_id').range(offset, offset + 499)
    if (error) throw new Error(error.message)
    sections.push(...(data ?? []).map(({ section_id, course_id, section_name, type, instructor }) => ({ section_id, course_id, section_name, type, instructor })))
    if (!data || data.length < 500) break
  }
  offerings.sort((a, b) => b.semester.year - a.semester.year || (b.semester.start_date ?? '').localeCompare(a.semester.start_date ?? '') || b.semester_id.localeCompare(a.semester_id))
  return { offerings, sections }
}
export async function loadCourseReviews(db: SupabaseClient, offerings: Offering[]): Promise<Review[]> {
  const reviews = new Map<number, Review>()
  // Feedback stays private: use its existing safe RPC and join offering metadata here.
  for (let start = 0; start < offerings.length; start += 4) {
    await Promise.all(offerings.slice(start, start + 4).map(async offering => {
      for (let offset = 0; ; offset += 20) {
        const { data, error } = await db.rpc('feedback_list', { selected_course: offering.course_id, page_offset: offset })
        if (error) throw new Error(error.message)
        for (const row of data ?? []) reviews.set(row.id, { ...row, course_id: offering.course_id, semester_id: offering.semester_id })
        if (!data || data.length < 20) break
      }
    }))
  }
  return [...reviews.values()].sort((a, b) => b.updated_at.localeCompare(a.updated_at) || b.id - a.id)
}
export function instructorStats(sections: FeedbackSection[], reviews: Review[]): Stat[] {
  const stats = new Map<string, { count: number; total: number }>()
  for (const section of sections) if (section.instructor?.trim()) stats.set(section.instructor, { count: 0, total: 0 })
  for (const review of reviews) {
    if (!review.section_id || !review.instructor?.trim()) continue
    const stat = stats.get(review.instructor) ?? { count: 0, total: 0 }
    stat.count++; stat.total += review.rating; stats.set(review.instructor, stat)
  }
  return [...stats].map(([instructor, { count, total }]) => ({ instructor, review_count: count, average_rating: count ? total / count : null })).sort((a, b) => a.instructor.localeCompare(b.instructor))
}
