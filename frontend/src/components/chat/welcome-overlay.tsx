'use client'

import { useEffect, useState } from 'react'
import { Sparkles, X } from 'lucide-react'
import { Logo } from '@/components/layout/logo'
import { Button } from '@/components/ui/button'

type Props = {
  username: string
  onDone: () => void
}

export function WelcomeOverlay({ username, onDone }: Props) {
  const [visible, setVisible] = useState(true)
  const [phase, setPhase] = useState(0)

  useEffect(() => {
    const t1 = setTimeout(() => setPhase(1), 300)
    const t2 = setTimeout(() => setPhase(2), 900)
    const t3 = setTimeout(() => {
      setVisible(false)
      onDone()
    }, 4200)
    return () => { clearTimeout(t1); clearTimeout(t2); clearTimeout(t3) }
  }, [onDone])

  if (!visible) return null

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center bg-background/90 backdrop-blur-md">
      <div className="absolute inset-0 page-gradient opacity-80" />
      <div className="relative mx-4 max-w-md text-center">
        <Button
          variant="ghost"
          size="icon"
          className="absolute -right-2 -top-12 text-muted-foreground"
          onClick={() => { setVisible(false); onDone() }}
        >
          <X className="h-5 w-5" />
        </Button>

        <div className={phase >= 0 ? 'animate-scale-in' : 'opacity-0'}>
          <Logo size="hero" className="mx-auto mb-6" />
        </div>

        <div className={phase >= 1 ? 'animate-fade-up' : 'opacity-0'}>
          <div className="mb-2 flex items-center justify-center gap-2 text-violet-500">
            <Sparkles className="h-5 w-5" />
            <span className="text-sm font-medium uppercase tracking-widest">Welcome</span>
            <Sparkles className="h-5 w-5" />
          </div>
          <h1 className="text-3xl font-bold md:text-4xl">
            Welcome back, <span className="gradient-text">{username}</span>!
          </h1>
          <p className="mt-3 text-muted-foreground">
            Ask me anything — coding, general knowledge, news, or creative ideas.
          </p>
        </div>

        <div className={phase >= 2 ? 'animate-fade-up-delay mt-8' : 'opacity-0'}>
          <div className="mx-auto h-1 w-32 overflow-hidden rounded-full bg-muted">
            <div className="h-full w-full gradient-bg animate-shimmer" style={{ backgroundImage: 'linear-gradient(90deg, transparent, white, transparent)' }} />
          </div>
        </div>
      </div>
    </div>
  )
}
