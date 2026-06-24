'use client'

import { useEffect, useState, useRef, useCallback } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Sparkles, Globe, Code2, Heart } from 'lucide-react'
import { Sidebar, SidebarTrigger } from '@/components/layout/sidebar'
import { ChatMessage } from '@/components/chat/chat-message'
import { ChatInput, TypingIndicator } from '@/components/chat/chat-input'
import { WelcomeOverlay } from '@/components/chat/welcome-overlay'
import { Logo } from '@/components/layout/logo'
import { api, streamChat, Message, Conversation } from '@/lib/api'
import { useAuth } from '@/hooks/use-auth'

const SUGGESTIONS = [
  { text: 'What is the capital of Pakistan?', icon: Globe },
  { text: 'Latest AI news 2026', icon: Sparkles },
  { text: 'Build a React todo app', icon: Code2 },
  { text: 'Explain love and friendship', icon: Heart },
  { text: 'Pandas EDA steps', icon: Code2 },
  { text: 'Who invented the computer?', icon: Globe },
]

const AGENT_KEY = 'nexora-agent'
const DATASET_ID_KEY = 'nexora-dataset-id'
const DATASET_NAME_KEY = 'nexora-dataset-name'
const AGENT_LABELS: Record<string, string> = {
  auto: 'Auto Route',
  web: 'Web Dev Agent',
  data_science: 'Data Science Agent',
  research: 'Research Agent',
}

export function ChatPage({ conversationId }: { conversationId?: string }) {
  const router = useRouter()
  const searchParams = useSearchParams()
  const { isAuthenticated, loading: authLoading, user } = useAuth()

  const [selectedAgent, setSelectedAgent] = useState('auto')

  const [conversations, setConversations] = useState<Conversation[]>([])
  const [messages, setMessages] = useState<Message[]>([])
  const [streaming, setStreaming] = useState('')
  const [activeAgent, setActiveAgent] = useState('')
  const [loading, setLoading] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [error, setError] = useState('')
  const [activeDataset, setActiveDataset] = useState('')
  const [showTyping, setShowTyping] = useState(false)
  const [showWelcome, setShowWelcome] = useState(false)
  const [draft, setDraft] = useState('')
  const endRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!authLoading && !isAuthenticated) router.replace('/login')
  }, [authLoading, isAuthenticated, router])

  useEffect(() => {
    const fromUrl = searchParams.get('agent')
    if (fromUrl) {
      localStorage.setItem(AGENT_KEY, fromUrl)
      setSelectedAgent(fromUrl)
    } else {
      setSelectedAgent(localStorage.getItem(AGENT_KEY) || 'auto')
    }
  }, [searchParams])

  const handleAgentSelect = (agent: string) => {
    localStorage.setItem(AGENT_KEY, agent)
    setSelectedAgent(agent)
  }

  useEffect(() => {
    setActiveDataset(localStorage.getItem(DATASET_NAME_KEY) || '')
  }, [])

  useEffect(() => {
    if (typeof window !== 'undefined' && sessionStorage.getItem('nexora-welcome') === '1') {
      setShowWelcome(true)
      sessionStorage.removeItem('nexora-welcome')
    }
  }, [])

  const fetchHistory = useCallback(async () => {
    try {
      const data = await api.getHistory()
      setConversations(data.conversations)
    } catch { /* empty */ }
  }, [])

  useEffect(() => { fetchHistory() }, [fetchHistory])

  useEffect(() => {
    if (conversationId) {
      api.getChat(conversationId).then((d) => setMessages(d.messages)).catch(() => setMessages([]))
    } else {
      setMessages([])
    }
  }, [conversationId])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streaming])

  const handleSendFixed = async (message: string) => {
    setError('')
    setLoading(true)
    setShowTyping(true)
    setActiveAgent(AGENT_LABELS[selectedAgent] || 'Nexora AI')
    let accumulated = ''
    let finalAgent = AGENT_LABELS[selectedAgent] || ''
    setMessages((prev) => [...prev, { role: 'user', content: message }])

    const datasetId = typeof window !== 'undefined' ? localStorage.getItem(DATASET_ID_KEY) : null

    try {
      await streamChat(
        {
          message,
          conversation_id: conversationId,
          agent_type: selectedAgent,
          dataset_id: datasetId || undefined,
        },
        (event) => {
          if (event.type === 'start') {
            setActiveAgent(event.agent)
            finalAgent = event.agent
          } else if (event.type === 'token') {
            setShowTyping(false)
            accumulated += event.content
            finalAgent = event.agent
            setActiveAgent(event.agent)
            setStreaming(accumulated)
          } else if (event.type === 'done') {
            setMessages((prev) => [
              ...prev,
              { role: 'assistant', content: accumulated, agent_used: event.agent || finalAgent },
            ])
            setStreaming('')
            setActiveAgent('')
            if (!conversationId) router.replace(`/chat/${event.conversation_id}?agent=${selectedAgent}`)
            fetchHistory()
          } else if (event.type === 'error') {
            setError(event.content)
          }
        }
      )
    } catch (err) {
      setMessages((prev) => prev.slice(0, -1))
      setError(err instanceof Error ? err.message : 'Failed to send')
    } finally {
      setLoading(false)
      setShowTyping(false)
      setStreaming('')
      setDraft('')
    }
  }

  const handleEditMessage = (index: number) => {
    const msg = messages[index]
    if (msg.role !== 'user' || loading) return
    setDraft(msg.content)
    setMessages((prev) => prev.slice(0, index))
    setError('')
  }

  const handleDelete = async (id: string) => {
    if (!confirm('Delete conversation?')) return
    await api.deleteChat(id)
    setConversations((p) => p.filter((c) => c.id !== id))
    if (conversationId === id) router.push('/chat')
  }

  if (authLoading) {
    return (
      <div className="page-gradient flex h-screen items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="page-gradient flex h-screen">
      {showWelcome && user && (
        <WelcomeOverlay username={user.username} onDone={() => setShowWelcome(false)} />
      )}
      <Sidebar
        conversations={conversations}
        onDelete={handleDelete}
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        activeId={conversationId}
        activeAgent={selectedAgent}
        onAgentSelect={handleAgentSelect}
      />
      <main className="flex min-w-0 flex-1 flex-col lg:ml-72">
        <header className="flex h-14 items-center gap-3 border-b border-border/50 bg-card/40 px-4 backdrop-blur-md">
          <SidebarTrigger onClick={() => setSidebarOpen(true)} />
          <Logo size="xs" showText layout="horizontal" className="hidden sm:flex" />
          <span className="ml-auto rounded-full bg-primary/10 px-3 py-1 text-xs font-medium text-primary">
            {AGENT_LABELS[selectedAgent] || 'Auto Route'}
          </span>
        </header>

        {activeDataset && selectedAgent === 'data_science' && (
          <div className="border-b border-violet-500/20 bg-violet-500/10 px-4 py-2 text-center text-xs text-violet-600 dark:text-violet-300">
            Using dataset: <strong>{activeDataset}</strong> — from Data Lab
          </div>
        )}

        <div className="flex-1 overflow-x-hidden overflow-y-auto">
          {messages.length === 0 && !streaming ? (
            <div className="flex h-full flex-col items-center justify-center gap-6 p-6 text-center">
              <div className="animate-fade-up">
                <Logo size="lg" className="mx-auto" />
              </div>
              <div className="animate-fade-up-delay max-w-lg">
                <h2 className="text-2xl font-bold md:text-3xl">
                  Hello{user ? `, ${user.username}` : ''}! <span className="gradient-text">How can I help?</span>
                </h2>
                <p className="mt-2 text-muted-foreground">
                  Coding, general knowledge, news, life advice — ask anything. I search the web for accurate answers.
                </p>
              </div>
              <div className="flex max-w-2xl flex-wrap justify-center gap-2 animate-fade-up-delay">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s.text}
                    onClick={() => handleSendFixed(s.text)}
                    className="flex items-center gap-2 rounded-full border border-border/60 bg-card/60 px-4 py-2.5 text-sm backdrop-blur-sm transition hover:border-primary/50 hover:bg-primary/5 hover:shadow-md"
                  >
                    <s.icon className="h-3.5 w-3.5 text-primary" />
                    {s.text}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto w-full max-w-4xl">
              {messages.map((m, i) => (
                <ChatMessage
                  key={i}
                  message={m}
                  onEdit={m.role === 'user' ? () => handleEditMessage(i) : undefined}
                />
              ))}
              {streaming && <ChatMessage message={{ role: 'assistant', content: streaming, agent_used: activeAgent }} />}
              {showTyping && !streaming && <TypingIndicator agent={activeAgent} />}
            </div>
          )}
          {error && <div className="mx-auto max-w-3xl p-4 text-sm text-red-500">{error}</div>}
          <div ref={endRef} />
        </div>

        <ChatInput
          onSend={handleSendFixed}
          disabled={loading}
          value={draft}
          onChange={setDraft}
          placeholder={draft ? 'Edit your message and send...' : 'Ask anything — coding, news, facts...'}
        />
      </main>
    </div>
  )
}