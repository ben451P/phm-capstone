import { useId, useRef, useState } from 'react'

export default function SemesterPicker({ semesters, selected, onChange, multiple = false, disabled = false }: { semesters: string[]; selected: string[]; onChange: (values: string[]) => void; multiple?: boolean; disabled?: boolean }) {
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(-1)
  const input = useRef<HTMLInputElement>(null)
  const id = useId()
  const words = search.toLowerCase().trim().split(/\s+/)
  const matches = semesters.filter(term => words.every(word => term.toLowerCase().includes(word)))
  const expanded = open && !disabled
  function choose(term: string) {
    onChange(multiple ? selected.includes(term) ? selected.filter(value => value !== term) : [...selected, term] : [term])
    setSearch(''); setActive(-1)
    if (!multiple) setOpen(false)
  }
  function move(direction: number) {
    setOpen(true)
    const next = !expanded || active < 0 ? direction > 0 ? 0 : matches.length - 1 : (active + direction + matches.length) % matches.length
    setActive(next)
    requestAnimationFrame(() => document.getElementById(`${id}-option-${next}`)?.scrollIntoView({ block: 'nearest' }))
  }
  return <div className="semester-picker mb-3" onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) { setOpen(false); setSearch(''); setActive(-1) }
  }}>
    <label className="form-label" htmlFor={id}>{multiple ? 'Semesters' : 'When did you take this class?'}</label>
    <div className="position-relative">
      <div className={`semester-input-wrap${disabled ? ' is-disabled' : ''}`}>
        <svg className="semester-search-icon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 4.5 4.5" /></svg>
        <input ref={input} id={id} className="form-control semester-input" role="combobox" aria-autocomplete="list" aria-expanded={expanded} aria-controls={`${id}-options`} aria-activedescendant={expanded && active >= 0 && active < matches.length ? `${id}-option-${active}` : undefined} aria-describedby={`${id}-help`} autoComplete="off" disabled={disabled}
          value={!multiple && !open ? selected[0] ?? '' : search}
          placeholder={multiple ? 'All semesters · type to filter' : 'Type a semester, e.g. Fall 2026'}
          onFocus={() => { setOpen(true); setActive(-1) }}
          onClick={() => setOpen(true)}
          onChange={event => { setSearch(event.target.value); setOpen(true); setActive(-1) }}
          onKeyDown={event => {
            if (event.key === 'ArrowDown' || event.key === 'ArrowUp') { event.preventDefault(); if (matches.length) move(event.key === 'ArrowDown' ? 1 : -1); else setOpen(true) }
            if (event.key === 'Enter' && expanded) { event.preventDefault(); const term = matches[active >= 0 ? active : 0]; if (term) choose(term) }
            if (event.key === 'Escape' && expanded) { event.preventDefault(); event.stopPropagation(); setOpen(false); setSearch(''); setActive(-1) }
          }} />
      </div>
      <div id={`${id}-options`} role="listbox" aria-label="Available semesters" aria-multiselectable={multiple || undefined} className="semester-menu" hidden={!expanded}>
        {matches.map((term, index) => <div key={term} id={`${id}-option-${index}`} role="option" aria-selected={selected.includes(term)} className={`semester-option${index === active ? ' is-active' : ''}`} onMouseDown={event => event.preventDefault()} onClick={() => { if (!disabled) choose(term) }}>
          <span>{term}</span><span aria-hidden="true" className="text-primary">{selected.includes(term) ? '✓' : '+'}</span>
        </div>)}
        {!matches.length && <div className="px-3 py-3 text-body-secondary" role="status">No matching semesters. Try a year or season.</div>}
      </div>
    </div>
    {multiple && selected.length > 0 && <div className="d-flex flex-wrap gap-2 mt-2">{selected.map(term => <button type="button" key={term} className="semester-chip" disabled={disabled} aria-label={`Remove ${term}`} onClick={() => { onChange(selected.filter(value => value !== term)); input.current?.focus() }}>{term}<span aria-hidden="true">×</span></button>)}<button type="button" className="btn btn-link btn-sm text-body-secondary" disabled={disabled} onClick={() => { onChange([]); input.current?.focus() }}>Clear all</button></div>}
    <p id={`${id}-help`} className="form-text mb-0">{multiple ? selected.length ? 'Showing the selected semesters. Add another or clear to see all.' : 'Showing every semester. Select one or more to narrow the conversation.' : 'Choose a semester to see its sections.'}</p>
  </div>
}
