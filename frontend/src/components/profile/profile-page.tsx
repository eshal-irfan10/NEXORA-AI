'use client'

import { useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import Image from 'next/image'
import { ArrowLeft, Mail, Calendar, MessageSquare, Hash, LogOut, Sparkles, ImageIcon, Download, Loader2 } from 'lucide-react'
import { Sidebar, SidebarTrigger } from '@/components/layout/sidebar'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { api, Conversation } from '@/lib/api'
import { useAuth } from '@/hooks/use-auth'
import { useTheme } from '@/hooks/use-theme'
import { Sun, Moon } from 'lucide-react'

export function ProfilePage() {
  const router = useRouter()
  const { isAuthenticated, loading: authLoading, user, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const [profile, setProfile] = useState<{ username: string; email: string; created_at: string; total_conversations: number; total_messages: number } | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [imagePrompt, setImagePrompt] = useState('')
  const [imageUrl, setImageUrl] = useState('')
  const [imageLoading, setImageLoading] = useState(false)
  const [imageError, setImageError] = useState('')

  useEffect(() => {
    if (!authLoading && !isAuthenticated) router.replace('/login')
  }, [authLoading, isAuthenticated, router])

  useEffect(() => {
    Promise.all([api.getProfile(), api.getHistory()])
      .then(([p, h]) => { setProfile(p as typeof profile); setConversations(h.conversations) })
      .catch(() => {})
  }, [])

  const generateImage = async () => {
    if (!imagePrompt.trim()) return
    setImageLoading(true)
    setImageError('')
    try {
      const res = await api.generateImage(imagePrompt.trim())
      setImageUrl(res.url)
    } catch (err) {
      setImageError(err instanceof Error ? err.message : 'Image generation failed')
    } finally {
      setImageLoading(false)
    }
  }

  if (authLoading || !profile) {
    return (
      <div className="page-gradient flex h-screen items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="page-gradient flex min-h-screen">
      <Sidebar conversations={conversations} onDelete={async (id) => { await api.deleteChat(id); setConversations((p) => p.filter((c) => c.id !== id)) }} open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <main className="flex-1 lg:ml-72">
        <header className="flex h-14 items-center justify-between border-b border-border/50 bg-card/40 px-4 backdrop-blur-md">
          <div className="flex items-center gap-2">
            <SidebarTrigger onClick={() => setSidebarOpen(true)} />
            <Button variant="ghost" size="sm" onClick={() => router.push('/chat')}><ArrowLeft className="h-4 w-4" /> Chat</Button>
          </div>
          <div className="flex gap-1">
            <Button variant="ghost" size="icon" onClick={toggle}>{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</Button>
            <Button variant="ghost" size="sm" className="text-red-500 hover:bg-red-500/10" onClick={() => { logout(); router.push('/login') }}>
              <LogOut className="h-4 w-4" /> Logout
            </Button>
          </div>
        </header>

        <div className="mx-auto max-w-2xl p-6 space-y-6">
          {/* Profile hero */}
          <div className="relative overflow-hidden rounded-2xl gradient-bg p-[1px] shadow-xl shadow-primary/20">
            <div className="rounded-2xl bg-card/95 p-8 text-center backdrop-blur">
              <div className="relative mx-auto mb-4 inline-block">
                <div className="absolute -inset-1 rounded-full gradient-bg opacity-60 blur animate-pulse" />
                <div className="relative flex h-24 w-24 items-center justify-center rounded-full gradient-bg text-4xl font-bold text-white shadow-lg">
                  {profile.username[0].toUpperCase()}
                </div>
              </div>
              <h1 className="text-3xl font-bold">{profile.username}</h1>
              <p className="mt-1 flex items-center justify-center gap-1 text-sm text-muted-foreground">
                <Sparkles className="h-3.5 w-3.5 text-violet-500" /> Nexora AI Member
              </p>
              <p className="mt-2 flex items-center justify-center gap-1 text-sm text-muted-foreground">
                <Mail className="h-3.5 w-3.5" /> {profile.email}
              </p>
              <p className="flex items-center justify-center gap-1 text-sm text-muted-foreground">
                <Calendar className="h-3.5 w-3.5" /> Joined {new Date(profile.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' })}
              </p>
            </div>
          </div>

          {/* Stats */}
          <div className="grid grid-cols-2 gap-4">
            <Card className="glass-card border-primary/20">
              <CardContent className="flex items-center gap-3 pt-6">
                <div className="rounded-xl bg-primary/10 p-3"><MessageSquare className="h-5 w-5 text-primary" /></div>
                <div>
                  <p className="text-3xl font-bold gradient-text">{profile.total_conversations}</p>
                  <p className="text-xs text-muted-foreground">Conversations</p>
                </div>
              </CardContent>
            </Card>
            <Card className="glass-card border-violet-500/20">
              <CardContent className="flex items-center gap-3 pt-6">
                <div className="rounded-xl bg-violet-500/10 p-3"><Hash className="h-5 w-5 text-violet-500" /></div>
                <div>
                  <p className="text-3xl font-bold gradient-text">{profile.total_messages}</p>
                  <p className="text-xs text-muted-foreground">Messages</p>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Image Studio */}
          <Card className="glass-card overflow-hidden">
            <div className="gradient-bg px-6 py-4">
              <h2 className="flex items-center gap-2 text-lg font-bold text-white">
                <ImageIcon className="h-5 w-5" /> AI Image Studio
              </h2>
              <p className="text-sm text-white/80">Free AI image creation — no API key needed</p>
            </div>
            <CardContent className="space-y-4 pt-6">
              <div className="flex gap-2">
                <Input
                  value={imagePrompt}
                  onChange={(e) => setImagePrompt(e.target.value)}
                  placeholder="e.g. futuristic city at sunset, cyberpunk style"
                  className="bg-background/50"
                  onKeyDown={(e) => e.key === 'Enter' && generateImage()}
                />
                <Button onClick={generateImage} disabled={imageLoading || !imagePrompt.trim()} className="gradient-bg border-0 shrink-0">
                  {imageLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Create'}
                </Button>
              </div>
              {imageError && <p className="text-sm text-red-500">{imageError}</p>}
              {imageUrl && (
                <div className="space-y-3">
                  <div className="overflow-hidden rounded-xl border border-border/50">
                    <Image src={imageUrl} alt={imagePrompt} width={768} height={768} className="w-full object-cover" unoptimized />
                  </div>
                  <a href={imageUrl} download target="_blank" rel="noreferrer">
                    <Button variant="outline" className="w-full"><Download className="h-4 w-4" /> Download Image</Button>
                  </a>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}
