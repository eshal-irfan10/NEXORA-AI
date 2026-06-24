'use client'

import { useRouter } from 'next/navigation'
import { Plus, Trash2, MessageSquare, User, LogOut, X, Code2, BarChart3, Search, Menu, Sun, Moon, Sparkles, ImageIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Logo } from '@/components/layout/logo'
import { useAuth } from '@/hooks/use-auth'
import { useTheme } from '@/hooks/use-theme'
import { Conversation } from '@/lib/api'
import { cn } from '@/lib/utils'

type Props = {
  conversations: Conversation[]
  onDelete: (id: string) => void
  open: boolean
  onClose: () => void
  activeId?: string
  activeAgent?: string
  onAgentSelect?: (agent: string) => void
}

const AGENTS = [
  { id: 'auto', label: 'Auto', icon: Sparkles },
  { id: 'web', label: 'Web Dev', icon: Code2 },
  { id: 'data_science', label: 'Data', icon: BarChart3 },
  { id: 'research', label: 'Research', icon: Search },
]

export function Sidebar({ conversations, onDelete, open, onClose, activeId, activeAgent = 'auto', onAgentSelect }: Props) {
  const router = useRouter()
  const { user, logout } = useAuth()
  const { dark, toggle } = useTheme()

  return (
    <>
      {open && <div className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden" onClick={onClose} />}
      <aside className={cn(
        'fixed left-0 top-0 z-50 flex h-full w-72 flex-col border-r border-border/60 bg-card/90 backdrop-blur-xl transition-transform lg:translate-x-0',
        open ? 'translate-x-0' : '-translate-x-full'
      )}>
        <div className="border-b border-border/50 p-4">
          <div className="flex items-center justify-between">
            <Logo size="sm" showText layout="horizontal" />
            <Button variant="ghost" size="icon" className="lg:hidden" onClick={onClose}><X className="h-5 w-5" /></Button>
          </div>
        </div>

        <div className="space-y-2 p-3">
          <Button className="w-full gradient-bg border-0 shadow-md shadow-primary/20" onClick={() => { router.push('/chat'); onClose() }}>
            <Plus className="h-4 w-4" /> New Chat
          </Button>
          <Button variant="outline" className="w-full" onClick={() => { router.push('/data'); onClose() }}>
            <BarChart3 className="h-4 w-4" /> Data Lab
          </Button>
          <Button variant="outline" className="w-full" onClick={() => { router.push('/profile'); onClose() }}>
            <ImageIcon className="h-4 w-4" /> Image Studio
          </Button>
        </div>

        <div className="px-3 py-1">
          <p className="mb-2 px-1 text-[10px] font-bold uppercase tracking-widest text-muted-foreground">Agents</p>
          <div className="grid grid-cols-2 gap-1">
            {AGENTS.map((a) => (
              <button
                key={a.id}
                onClick={() => { onAgentSelect?.(a.id); router.push(activeId ? `/chat/${activeId}?agent=${a.id}` : `/chat?agent=${a.id}`); onClose() }}
                className={cn(
                  'flex items-center gap-1.5 rounded-lg px-2 py-2 text-xs transition',
                  activeAgent === a.id
                    ? 'bg-primary/15 text-primary font-medium ring-1 ring-primary/30'
                    : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                )}
              >
                <a.icon className="h-3.5 w-3.5" /> {a.label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-2 py-2">
          <p className="px-2 py-1 text-[10px] font-bold uppercase tracking-widest text-muted-foreground">History</p>
          {conversations.length === 0 ? (
            <p className="px-2 py-4 text-sm text-muted-foreground">No chats yet — start one!</p>
          ) : (
            conversations.map((c) => (
              <div
                key={c.id}
                onClick={() => { router.push(`/chat/${c.id}`); onClose() }}
                className={cn(
                  'group flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2.5 text-sm transition hover:bg-muted/80',
                  activeId === c.id && 'bg-primary/10 border-l-2 border-primary'
                )}
              >
                <MessageSquare className="h-3.5 w-3.5 shrink-0 text-primary/70" />
                <span className="flex-1 truncate">{c.title}</span>
                <button
                  onClick={(e) => { e.stopPropagation(); onDelete(c.id) }}
                  className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-red-500"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="border-t border-border/50 p-3 space-y-2">
          <div className="flex items-center gap-2 rounded-lg bg-muted/50 px-3 py-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full gradient-bg text-xs font-bold text-white">
              {user?.username?.[0]?.toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="truncate text-sm font-medium">{user?.username}</p>
              <p className="truncate text-[10px] text-muted-foreground">{user?.email}</p>
            </div>
          </div>
          <div className="flex gap-1">
            <Button variant="outline" size="sm" className="flex-1" onClick={() => { router.push('/profile'); onClose() }}>
              <User className="h-3.5 w-3.5" /> Profile
            </Button>
            <Button variant="ghost" size="icon" onClick={toggle}>
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>
            <Button variant="ghost" size="icon" className="text-red-500 hover:text-red-600 hover:bg-red-500/10" onClick={() => { logout(); router.push('/login') }}>
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </aside>
    </>
  )
}

export function SidebarTrigger({ onClick }: { onClick: () => void }) {
  return (
    <Button variant="ghost" size="icon" className="lg:hidden" onClick={onClick}>
      <Menu className="h-5 w-5" />
    </Button>
  )
}
