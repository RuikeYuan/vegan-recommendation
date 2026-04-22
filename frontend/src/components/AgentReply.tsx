interface Props {
  reply: string
}

export default function AgentReply({ reply }: Props) {
  return (
    <div className="rounded-2xl border border-green-100 bg-green-50 p-5 shadow-sm">
      <div className="mb-2 flex items-center gap-2">
        <span className="text-lg">🌿</span>
        <span className="text-xs font-semibold uppercase tracking-wide text-green-700">
          AI Recommendation
        </span>
      </div>
      <p className="text-sm leading-relaxed text-gray-700 whitespace-pre-wrap">{reply}</p>
    </div>
  )
}
