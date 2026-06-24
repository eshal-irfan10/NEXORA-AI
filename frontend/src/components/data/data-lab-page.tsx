'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, BarChart3, Loader2, Trash2, Upload, FileSpreadsheet, Sun, Moon } from 'lucide-react'
import { Sidebar, SidebarTrigger } from '@/components/layout/sidebar'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { api, Conversation, DatasetAnalysis, DatasetUpload } from '@/lib/api'
import { useAuth } from '@/hooks/use-auth'
import { useTheme } from '@/hooks/use-theme'
import { ChatMessage } from '@/components/chat/chat-message'

const DATASET_ID_KEY = 'nexora-dataset-id'
const DATASET_NAME_KEY = 'nexora-dataset-name'

export function DataLabPage() {
  const router = useRouter()
  const { isAuthenticated, loading: authLoading } = useAuth()
  const { dark, toggle } = useTheme()
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [analyzing, setAnalyzing] = useState(false)
  const [error, setError] = useState('')
  const [upload, setUpload] = useState<DatasetUpload | null>(null)
  const [analysis, setAnalysis] = useState<DatasetAnalysis | null>(null)
  const [activeName, setActiveName] = useState('')

  useEffect(() => {
    if (!authLoading && !isAuthenticated) router.replace('/login')
  }, [authLoading, isAuthenticated, router])

  useEffect(() => {
    api.getHistory().then((h) => setConversations(h.conversations)).catch(() => {})
    setActiveName(localStorage.getItem(DATASET_NAME_KEY) || '')
  }, [])

  const handleFile = async (file: File | null) => {
    if (!file) return
    setError('')
    setUploading(true)
    setAnalysis(null)
    try {
      const result = await api.uploadDataset(file)
      setUpload(result)
      localStorage.setItem(DATASET_ID_KEY, result.dataset_id)
      localStorage.setItem(DATASET_NAME_KEY, result.filename)
      setActiveName(result.filename)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const runAnalysis = async () => {
    if (!upload) return
    setAnalyzing(true)
    setError('')
    try {
      const result = await api.analyzeDataset(upload.dataset_id)
      setAnalysis(result)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  const clearDataset = async () => {
    const id = upload?.dataset_id || localStorage.getItem(DATASET_ID_KEY)
    if (id) {
      try { await api.deleteDataset(id) } catch { /* ignore */ }
    }
    localStorage.removeItem(DATASET_ID_KEY)
    localStorage.removeItem(DATASET_NAME_KEY)
    setUpload(null)
    setAnalysis(null)
    setActiveName('')
  }

  if (authLoading) {
    return (
      <div className="page-gradient flex h-screen items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="page-gradient flex min-h-screen">
      <Sidebar
        conversations={conversations}
        onDelete={async (id) => { await api.deleteChat(id); setConversations((p) => p.filter((c) => c.id !== id)) }}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeAgent="data_science"
      />
      <main className="flex min-w-0 flex-1 flex-col lg:ml-72">
        <header className="flex h-14 items-center justify-between border-b border-border/50 bg-card/40 px-4 backdrop-blur-md">
          <div className="flex items-center gap-2">
            <SidebarTrigger onClick={() => setSidebarOpen(true)} />
            <Button variant="ghost" size="sm" onClick={() => router.push('/chat?agent=data_science')}>
              <ArrowLeft className="h-4 w-4" /> Chat
            </Button>
            <span className="hidden text-sm font-medium sm:inline">Data Lab</span>
          </div>
          <Button variant="ghost" size="icon" onClick={toggle}>
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </header>

        <div className="mx-auto w-full max-w-4xl space-y-6 p-4 sm:p-6">
          <div className="text-center">
            <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-500/10 text-violet-500">
              <BarChart3 className="h-7 w-7" />
            </div>
            <h1 className="text-2xl font-bold">Nexora <span className="gradient-text">Data Lab</span></h1>
            <p className="mt-2 text-sm text-muted-foreground">
              Upload a CSV — real Pandas analysis with charts. Then chat about your data with the Data Science agent.
            </p>
          </div>

          <Card className="glass-card border-border/60">
            <CardContent className="space-y-4 p-6">
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-primary/30 bg-primary/5 px-6 py-10 transition hover:border-primary/50 hover:bg-primary/10">
                <Upload className="mb-3 h-8 w-8 text-primary" />
                <span className="font-medium">Upload CSV file</span>
                <span className="mt-1 text-xs text-muted-foreground">Max 5 MB · .csv only</span>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  className="hidden"
                  disabled={uploading}
                  onChange={(e) => handleFile(e.target.files?.[0] || null)}
                />
              </label>

              {uploading && (
                <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" /> Uploading...
                </div>
              )}

              {upload && (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-muted/50 px-4 py-3">
                    <div className="flex items-center gap-2 text-sm">
                      <FileSpreadsheet className="h-4 w-4 text-primary" />
                      <span className="font-medium">{upload.filename}</span>
                      <span className="text-muted-foreground">
                        {upload.rows.toLocaleString()} rows · {upload.column_count} columns
                      </span>
                    </div>
                    <div className="flex gap-2">
                      <Button size="sm" className="gradient-bg border-0" onClick={runAnalysis} disabled={analyzing}>
                        {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <BarChart3 className="h-4 w-4" />}
                        Run Pandas EDA
                      </Button>
                      <Button size="sm" variant="outline" onClick={clearDataset}>
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>

                  <div className="overflow-x-auto rounded-xl border border-border/60">
                    <table className="w-full min-w-[480px] text-left text-sm">
                      <thead className="bg-muted/60 text-xs uppercase text-muted-foreground">
                        <tr>
                          {upload.columns.map((c) => (
                            <th key={c.name} className="px-3 py-2 font-medium">{c.name}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {upload.preview.map((row, i) => (
                          <tr key={i} className="border-t border-border/40">
                            {upload.columns.map((c) => (
                              <td key={c.name} className="max-w-[200px] truncate px-3 py-2">{String(row[c.name] ?? '')}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {activeName && !upload && (
                <p className="text-center text-sm text-muted-foreground">
                  Active dataset in chat: <strong>{activeName}</strong> — upload a new CSV to replace it.
                </p>
              )}

              {error && <p className="text-center text-sm text-red-500">{error}</p>}
            </CardContent>
          </Card>

          {analysis && (
            <Card className="glass-card border-border/60">
              <CardContent className="p-4 sm:p-6">
                <ChatMessage
                  message={{
                    role: 'assistant',
                    content: analysis.report_markdown,
                    agent_used: 'Data Science Agent',
                  }}
                />
                {analysis.charts.length > 0 && (
                  <div className="mt-4 grid gap-4 sm:grid-cols-2">
                    {analysis.charts.map((chart) => (
                      <div key={chart.title} className="overflow-hidden rounded-xl border border-border/60 bg-card p-3">
                        <p className="mb-2 text-sm font-medium">{chart.title}</p>
                        <img
                          src={`data:image/png;base64,${chart.image_base64}`}
                          alt={chart.title}
                          className="w-full rounded-lg"
                        />
                      </div>
                    ))}
                  </div>
                )}
                <div className="mt-6 text-center">
                  <Button onClick={() => router.push('/chat?agent=data_science')}>
                    Ask questions about this data in Chat
                  </Button>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  )
}
