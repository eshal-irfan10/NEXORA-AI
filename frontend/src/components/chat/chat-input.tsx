'use client'

import { useState, useRef, useEffect } from 'react'
import { Send } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

type Props = {
  onSend: (msg: string) => void
  disabled?: boolean
  placeholder?: string
  value?: string
  onChange?: (value: string) => void
}

export function ChatInput({ onSend, disabled, placeholder = 'Message Nexora AI...', value, onChange }: Props) {
  const [internal, setInternal] = useState('')
  const text = value !== undefined ? value : internal
  const setText = onChange ?? setInternal
  const ref = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    const el = ref.current
    if (el) { el.style.height = 'auto'; el.style.height = `${Math.min(el.scrollHeight, 160)}px` }
  }, [text])

  const submit = () => {
    const t = text.trim()
    if (!t || disabled) return
    onSend(t)
    setText('')
  }

  useEffect(() => {
    if (value && ref.current) ref.current.focus()
  }, [value])

  return (
    <div className="border-t border-border/50 bg-card/40 p-4 backdrop-blur-md">
      <div className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-border/60 bg-card/80 p-2 shadow-lg backdrop-blur-xl focus-within:ring-2 focus-within:ring-primary/40">
        <textarea
          ref={ref}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() } }}
          placeholder={placeholder}
          disabled={disabled}
          rows={1}
          className="max-h-40 flex-1 resize-none bg-transparent px-2 py-2 text-sm outline-none placeholder:text-muted-foreground"
        />
        <Button size="icon" onClick={submit} disabled={disabled || !text.trim()} className="shrink-0 rounded-xl gradient-bg border-0">
          <Send className="h-4 w-4" />
        </Button>
      </div>
      <p className="mt-2 text-center text-xs text-muted-foreground">
        Nexora AI — Your Intelligent Development Partner · Multi-agent powered
      </p>
    </div>
  )
}

export function TypingIndicator({ agent }: { agent?: string }) {
  return (
    <div className="flex items-center gap-3 px-8 py-4 text-sm text-muted-foreground">
      <div className="flex gap-1">
        {[0, 1, 2].map((i) => (
          <span key={i} className="h-2 w-2 animate-pulse rounded-full bg-primary" style={{ animationDelay: `${i * 0.2}s` }} />
        ))}
      </div>
      {agent ? `${agent} is thinking...` : 'Agents collaborating...'}
    </div>
  )
}
