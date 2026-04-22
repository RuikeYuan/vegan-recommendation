"use client"

import { useState } from "react"

const DIET_OPTIONS = [
  { value: "high-protein", label: "High Protein" },
  { value: "gluten-free", label: "Gluten-Free" },
  { value: "oil-free", label: "Oil-Free" },
  { value: "raw", label: "Raw" },
]

interface Props {
  onSearch: (query: string, dietTags: string[]) => void
  loading: boolean
}

export default function SearchBar({ onSearch, loading }: Props) {
  const [query, setQuery] = useState("")
  const [selected, setSelected] = useState<string[]>([])

  function toggleTag(tag: string) {
    setSelected(prev =>
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    )
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!query.trim()) return
    onSearch(query.trim(), selected)
  }

  return (
    <form onSubmit={handleSubmit} className="w-full space-y-3">
      <div className="flex gap-2">
        <input
          type="text"
          value={query}
          onChange={e => setQuery(e.target.value)}
          placeholder="e.g. high protein vegan lunch near me"
          className="flex-1 rounded-xl border border-green-200 bg-white px-4 py-3 text-sm shadow-sm outline-none focus:border-green-500 focus:ring-2 focus:ring-green-100"
        />
        <button
          type="submit"
          disabled={loading || !query.trim()}
          className="rounded-xl bg-green-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-green-700 disabled:opacity-40"
        >
          {loading ? "Thinking…" : "Find"}
        </button>
      </div>

      <div className="flex flex-wrap gap-2">
        {DIET_OPTIONS.map(opt => (
          <button
            key={opt.value}
            type="button"
            onClick={() => toggleTag(opt.value)}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
              selected.includes(opt.value)
                ? "border-green-600 bg-green-600 text-white"
                : "border-green-200 bg-white text-green-700 hover:border-green-400"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>
    </form>
  )
}
