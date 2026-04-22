import type { Restaurant } from "@/lib/api"

const VEGAN_TYPE_LABEL: Record<string, { label: string; color: string }> = {
  fully_vegan:       { label: "100% Vegan",       color: "bg-green-600 text-white" },
  vegan_friendly:    { label: "Vegan Friendly",    color: "bg-green-100 text-green-800" },
  has_vegan_options: { label: "Has Vegan Options", color: "bg-yellow-100 text-yellow-800" },
  not_vegan:         { label: "Not Vegan",         color: "bg-gray-100 text-gray-500" },
}

function VeganScore({ score }: { score: number }) {
  const pct = Math.round(score * 100)
  const color = pct >= 80 ? "bg-green-500" : pct >= 50 ? "bg-yellow-400" : "bg-gray-300"
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-20 rounded-full bg-gray-100 overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-gray-500">{pct}%</span>
    </div>
  )
}

function Stars({ rating }: { rating: number }) {
  return (
    <span className="text-xs text-gray-500">
      {"★".repeat(Math.round(rating))}{"☆".repeat(5 - Math.round(rating))} {rating.toFixed(1)}
    </span>
  )
}

export default function RestaurantCard({ r, rank }: { r: Restaurant; rank: number }) {
  const typeInfo = VEGAN_TYPE_LABEL[r.vegan_type] ?? VEGAN_TYPE_LABEL.has_vegan_options

  return (
    <div className="rounded-2xl border border-gray-100 bg-white p-4 shadow-sm transition hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-green-600 text-xs font-bold text-white">
            {rank}
          </span>
          <h3 className="font-semibold text-gray-900">{r.name}</h3>
        </div>
        <span className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${typeInfo.color}`}>
          {typeInfo.label}
        </span>
      </div>

      <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-gray-500">
        {r.google_rating > 0 && <Stars rating={r.google_rating} />}
        <span>{r.distance_km} km away</span>
        {r.cuisine && <span className="capitalize">{r.cuisine}</span>}
        {"€".repeat(Math.max(r.price_level, 1))}
      </div>

      <div className="mt-2">
        <VeganScore score={r.vegan_score} />
      </div>

      {r.signature_dishes.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {r.signature_dishes.slice(0, 4).map(d => (
            <span key={d} className="rounded-full bg-gray-50 px-2 py-0.5 text-xs text-gray-600 border border-gray-100">
              {d}
            </span>
          ))}
        </div>
      )}

      {r.ai_summary && (
        <p className="mt-2 text-xs leading-relaxed text-gray-500">{r.ai_summary}</p>
      )}

      {r.diet_tags.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {r.diet_tags.map(t => (
            <span key={t} className="rounded-full bg-green-50 px-2 py-0.5 text-xs font-medium text-green-700">
              {t}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
