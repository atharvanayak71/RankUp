import { useCallback, useEffect, useState } from 'react'
import { Activity, AlertCircle, CheckCircle2, Database, Loader2, RefreshCw } from 'lucide-react'
import { fetchAppHealth, fetchDbHealth } from '../services/healthService'

function extractErrorMessage(err) {
  const apiMessage = err?.response?.data?.error?.message
  if (apiMessage) return apiMessage
  if (err?.message) return err.message
  return 'Unable to reach backend service.'
}

function StatusCard({ title, icon: Icon, state }) {
  const isLoading = state.status === 'loading'
  const isOk = state.status === 'success'

  return (
    <div
      className="rounded-[var(--ru-radius-lg)] border border-line bg-surface p-[var(--ru-space-card)]"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span
            className="flex h-9 w-9 items-center justify-center rounded-[var(--ru-radius-md)]"
            style={{ backgroundColor: 'var(--ru-accent-soft)', color: 'var(--ru-accent)' }}
          >
            <Icon className="h-4 w-4" />
          </span>
          <h2 className="text-base font-medium text-ink">{title}</h2>
        </div>

        {isLoading && (
          <span
            className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
            style={{ backgroundColor: 'var(--ru-status-warning-soft)', color: 'var(--ru-status-warning)' }}
          >
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Checking
          </span>
        )}
        {isOk && (
          <span
            className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
            style={{ backgroundColor: 'var(--ru-status-success-soft)', color: 'var(--ru-status-success)' }}
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Healthy
          </span>
        )}
        {state.status === 'error' && (
          <span
            className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium"
            style={{ backgroundColor: 'var(--ru-status-error-soft)', color: 'var(--ru-status-error)' }}
          >
            <AlertCircle className="h-3.5 w-3.5" />
            Unavailable
          </span>
        )}
      </div>

      <div className="mt-4 text-sm text-ink-muted">
        {isLoading && <p>Querying endpoint...</p>}
        {isOk && (
          <dl className="space-y-1.5">
            {Object.entries(state.data || {}).map(([key, value]) => (
              <div key={key} className="flex items-center justify-between gap-4 border-b border-line/60 pb-1 last:border-b-0">
                <dt className="text-ink-subtle capitalize">{key}</dt>
                <dd className="font-mono text-xs text-ink">{String(value)}</dd>
              </div>
            ))}
          </dl>
        )}
        {state.status === 'error' && (
          <p className="text-sm" style={{ color: 'var(--ru-status-error)' }}>
            {state.error}
          </p>
        )}
      </div>
    </div>
  )
}

export default function StatusPage() {
  const [appHealth, setAppHealth] = useState({ status: 'loading', data: null, error: null })
  const [dbHealth, setDbHealth] = useState({ status: 'loading', data: null, error: null })

  const runHealthChecks = useCallback(async () => {
    const [appResult, dbResult] = await Promise.allSettled([
      fetchAppHealth(),
      fetchDbHealth(),
    ])

    const nextApp =
      appResult.status === 'fulfilled'
        ? { status: 'success', data: appResult.value, error: null }
        : { status: 'error', data: null, error: extractErrorMessage(appResult.reason) }

    const nextDb =
      dbResult.status === 'fulfilled'
        ? { status: 'success', data: dbResult.value, error: null }
        : { status: 'error', data: null, error: extractErrorMessage(dbResult.reason) }

    return { nextApp, nextDb }
  }, [])

  const handleRefresh = async () => {
    setAppHealth({ status: 'loading', data: null, error: null })
    setDbHealth({ status: 'loading', data: null, error: null })
    const { nextApp, nextDb } = await runHealthChecks()
    setAppHealth(nextApp)
    setDbHealth(nextDb)
  }

  useEffect(() => {
    let active = true
    runHealthChecks().then(({ nextApp, nextDb }) => {
      if (!active) return
      setAppHealth(nextApp)
      setDbHealth(nextDb)
    })
    return () => {
      active = false
    }
  }, [runHealthChecks])

  return (
    <main className="min-h-screen bg-canvas px-4 py-12 text-ink">
      <div className="mx-auto max-w-2xl space-y-[var(--ru-space-section)]">
        <header className="flex flex-wrap items-center justify-between gap-4 border-b border-line pb-6">
          <div>
            <div className="inline-flex items-center gap-2">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: 'var(--ru-accent)' }}
              />
              <span className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
                Platform Status
              </span>
            </div>
            <h1 className="mt-1 text-3xl font-semibold tracking-tight text-ink">
              RankUp
            </h1>
            <p className="mt-1 text-sm text-ink-muted">
              Phase 1 local environment connectivity check.
            </p>
          </div>

          <button
            type="button"
            onClick={handleRefresh}
            className="inline-flex cursor-pointer items-center gap-2 rounded-[var(--ru-radius-md)] bg-accent px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-accent-hover"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </button>
        </header>

        <section className="grid gap-4 sm:grid-cols-2">
          <StatusCard title="API Service (/health)" icon={Activity} state={appHealth} />
          <StatusCard title="Database (/health/db)" icon={Database} state={dbHealth} />
        </section>
      </div>
    </main>
  )
}
