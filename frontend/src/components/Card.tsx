import { type ReactNode } from 'react'

export default function Card({ title, children }: { title?: string; children: ReactNode }) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
      {title ? <div className="mb-3 text-sm font-semibold text-gray-800">{title}</div> : null}
      {children}
    </div>
  )
}

