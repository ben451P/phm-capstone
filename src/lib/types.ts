export type Section = { section_id: number; course_id: number; course_code: string; course_name: string; semester_id: string; section_name: string; type: string; location: string }
export type Member = { first_name: string; last_name: string; email: string | null; phone_number: string | null }
export type Profile = Member & { visible: boolean }
