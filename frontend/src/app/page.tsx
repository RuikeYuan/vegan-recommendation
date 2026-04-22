"use client"

import { useState, useEffect } from "react"
import SearchBar from "@/components/SearchBar"
import AgentReply from "@/components/AgentReply"
import RestaurantCard from "@/components/RestaurantCard"
import { getRecommendation, type Restaurant } from "@/lib/api"

type LocationState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ready"; lat: number; lng: number }
  | { status: "error"; message: string }

export default function Home() {
  const [location, setLocation] = useState<LocationState>({ status: "idle" })
  const [loading, setLoading] = useState(false)
  const [agentReply, setAgentReply] = useState<string | null>(null)
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLocation({ status: "loading" })
    const timer = setTimeout(
      () => setLocation({ status: "error", message: "Location timed out. Using Amsterdam centre." }),
      5000,
    )
    navigator.geolocation.getCurrentPosition(
      pos => {
        clearTimeout(timer)
        setLocation({ status: "ready", lat: pos.coords.latitude, lng: pos.coords.longitude })
      },
      () => {
        clearTimeout(timer)
        setLocation({ status: "error", message: "Location access denied. Using Amsterdam centre." })
      },
      { timeout: 5000 },
    )
    return () => clearTimeout(timer)
  }, [])

  async function handleSearch(query: string, dietTags: string[]) {
    const lat = location.status === "ready" ? location.lat : 52.3676
    const lng = location.status === "ready" ? location.lng : 4.9041

    setLoading(true)
    setError(null)
    setAgentReply(null)
    setRestaurants([])

    try {
      const data = await getRecommendation({ lat, lng, query, dietTags })
      setAgentReply(data.agent_reply)
      setRestaurants(data.restaurants ?? [])
    } catch {
      setError("Could not reach the recommendation API. Is the backend running?")
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-linear-to-b from-green-50 to-white">
      {/* Header */}
      <div className="border-b border-green-100 bg-white/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="mx-auto max-w-2xl px-4 py-4 flex items-center gap-3">
          <span className="text-2xl">🌱</span>
          <div>
            <h1 className="text-base font-bold text-gray-900">Vegan Recommend</h1>
            <p className="text-xs text-gray-400">AI-powered vegan food guide · Amsterdam</p>
          </div>
          <div className="ml-auto text-xs text-gray-400">
            {location.status === "loading" && "📍 Getting location…"}
            {location.status === "ready" && "📍 Location ready"}
            {location.status === "error" && "📍 Amsterdam (default)"}
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-2xl px-4 py-8 space-y-6">
        {/* Search */}
        <SearchBar onSearch={handleSearch} loading={loading} />

        {/* Loading skeleton */}
        {loading && (
          <div className="space-y-3 animate-pulse">
            <div className="h-24 rounded-2xl bg-green-100" />
            {[1, 2, 3].map(i => (
              <div key={i} className="h-32 rounded-2xl bg-gray-100" />
            ))}
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-600">
            {error}
          </div>
        )}

        {/* AI reply */}
        {agentReply && !loading && <AgentReply reply={agentReply} />}

        {/* Restaurant list */}
        {restaurants.length > 0 && !loading && (
          <div className="space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-400">
              {restaurants.length} restaurants found
            </p>
            {restaurants.map((r, i) => (
              <RestaurantCard key={r.osm_id} r={r} rank={i + 1} />
            ))}
          </div>
        )}

        {/* Empty state */}
        {!loading && !agentReply && restaurants.length === 0 && !error && (
          <div className="text-center py-16 text-gray-400 space-y-2">
            <p className="text-4xl">🥗</p>
            <p className="text-sm">Tell me what you feel like eating</p>
          </div>
        )}
      </div>
    </main>
  )
}
