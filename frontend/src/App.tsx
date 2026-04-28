import { type ReactNode, useState } from 'react'
import DatasetBias from './pages/DatasetBias'
import ModelFairness from './pages/ModelFairness'
import Mitigation from './pages/Mitigation'
import Dashboard from './pages/Dashboard'

type Page = 'dataset' | 'model' | 'mitigation' | 'dashboard'

export default function App() {
  const [page, setPage] = useState<Page>('dataset')

  return (
    <div className="min-h-screen bg-gray-50 text-gray-900">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <div className="font-semibold">Unbiased AI Decision</div>
          <nav className="flex gap-2">
            <NavButton
              active={page === 'dataset'}
              onClick={() => setPage('dataset')}
            >
              Dataset Bias
            </NavButton>
            <NavButton
              active={page === 'model'}
              onClick={() => setPage('model')}
            >
              Model Fairness
            </NavButton>
            <NavButton
              active={page === 'mitigation'}
              onClick={() => setPage('mitigation')}
            >
              Mitigation
            </NavButton>
            <NavButton
              active={page === 'dashboard'}
              onClick={() => setPage('dashboard')}
            >
              Reports
            </NavButton>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {page === 'dataset' ? <DatasetBias /> : null}
        {page === 'model' ? <ModelFairness /> : null}
        {page === 'mitigation' ? <Mitigation /> : null}
        {page === 'dashboard' ? <Dashboard /> : null}
      </main>
    </div>
  )
}

function NavButton({
  active,
  onClick,
  children,
}: {
  active: boolean
  onClick: () => void
  children: ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={[
        'rounded-md border px-3 py-2 text-sm transition',
        active
          ? 'border-purple-500 bg-purple-50 text-purple-900'
          : 'border-gray-200 bg-white text-gray-700 hover:bg-gray-50',
      ].join(' ')}
    >
      {children}
    </button>
  )
}
