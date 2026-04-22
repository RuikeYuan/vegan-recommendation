export interface Restaurant {
  osm_id: string
  name: string
  lat: number
  lng: number
  cuisine: string | null
  vegan_type: string
  vegan_score: number
  google_rating: number
  price_level: number
  signature_dishes: string[]
  diet_tags: string[]
  ai_summary: string
  distance_km: number
  final_score: number
}

export interface RecommendResponse {
  query: string
  agent_reply: string | null
  restaurants?: Restaurant[]
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"

export async function getRecommendation(params: {
  lat: number
  lng: number
  query: string
  maxDistanceKm?: number
  dietTags?: string[]
  cuisine?: string
  maxPriceLevel?: number
}): Promise<RecommendResponse> {
  const url = new URL(`${API_BASE}/recommend`)
  url.searchParams.set("lat", String(params.lat))
  url.searchParams.set("lng", String(params.lng))
  url.searchParams.set("query", params.query)
  if (params.maxDistanceKm) url.searchParams.set("max_distance_km", String(params.maxDistanceKm))
  if (params.dietTags?.length) url.searchParams.set("diet_tags", params.dietTags.join(","))
  if (params.cuisine) url.searchParams.set("cuisine", params.cuisine)
  if (params.maxPriceLevel != null) url.searchParams.set("max_price_level", String(params.maxPriceLevel))

  const res = await fetch(url.toString())
  if (!res.ok) throw new Error(`API error ${res.status}`)
  return res.json()
}
