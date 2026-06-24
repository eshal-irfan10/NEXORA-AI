'use client'

import { useState, ReactNode } from 'react'
import ReactMarkdown from 'react-markdown'
import type { Components } from 'react-markdown'
import { User, Bot, Copy, Check, Pencil } from 'lucide-react'
import { Message } from '@/lib/api'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

function extractText(node: ReactNode): string {
  if (typeof node === 'string') return node
  if (typeof node === 'number') return String(node)
  if (Array.isArray(node)) return node.map(extractText).join('')
  if (node && typeof node === 'object' && 'props' in node) {
    return extractText((node as { props: { children?: ReactNode } }).props.children)
  }
  return ''
}

function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false)

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch { /* ignore */ }
  }

  return (
    <Button
      type="button"
      variant="ghost"
      size="sm"
      onClick={copy}
      className="h-7 gap-1 rounded-lg px-2 text-xs text-muted-foreground hover:text-foreground"
    >
      {copied ? <Check className="h-3.5 w-3.5 text-green-500" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? 'Copied' : label}
    </Button>
  )
}

function CodeBlock({ children }: { children?: ReactNode }) {
  const code = extractText(children).replace(/\n$/, '')

  return (
    <div className="group/code relative mb-3">
      <div className="absolute right-2 top-2 z-10 opacity-100 sm:opacity-0 sm:transition sm:group-hover/code:opacity-100">
        <CopyButton text={code} label="Copy code" />
      </div>
      <pre className="chat-code-scroll max-w-full overflow-x-auto rounded-xl border border-border/60 bg-muted/70 p-4 pt-10 text-sm shadow-inner dark:bg-muted/40">
        {children}
      </pre>
    </div>
  )
}

const markdownComponents: Components = {
  p: ({ children }) => <p className="mb-3 break-words leading-relaxed last:mb-0">{children}</p>,
  h1: ({ children }) => <h1 className="mb-3 mt-4 text-xl font-bold">{children}</h1>,
  h2: ({ children }) => <h2 className="mb-2 mt-4 text-lg font-bold">{children}</h2>,
  h3: ({ children }) => <h3 className="mb-2 mt-4 text-base font-semibold">{children}</h3>,
  ul: ({ children }) => <ul className="mb-3 list-disc space-y-1 break-words pl-5">{children}</ul>,
  ol: ({ children }) => <ol className="mb-3 list-decimal space-y-1 break-words pl-5">{children}</ol>,
  li: ({ children }) => <li className="break-words">{children}</li>,
  a: ({ href, children }) => (
    <a href={href} className="break-all text-primary underline" target="_blank" rel="noreferrer">
      {children}
    </a>
  ),
  blockquote: ({ children }) => (
    <blockquote className="mb-3 border-l-4 border-primary/40 pl-4 italic text-muted-foreground">
      {children}
    </blockquote>
  ),
  hr: () => <hr className="my-4 border-border" />,
  pre: ({ children }) => <CodeBlock>{children}</CodeBlock>,
  code: ({ className, children, ...props }) => {
    const text = String(children ?? '')
    const isBlock = Boolean(className) || text.includes('\n')
    if (isBlock) {
      return (
        <code className={cn('block min-w-0 font-mono text-[0.8125rem] leading-relaxed', className)} {...props}>
          {children}
        </code>
      )
    }
    return (
      <code className="rounded-md bg-muted px-1.5 py-0.5 font-mono text-[0.85em]" {...props}>
        {children}
      </code>
    )
  },
}

type Props = {
  message: Message
  onEdit?: () => void
}

export function ChatMessage({ message, onEdit }: Props) {
  const isUser = message.role === 'user'

  return (
    <div
      className={cn(
        'group/msg flex gap-3 px-3 py-4 sm:gap-4 sm:px-4 sm:py-5 md:px-6 lg:px-8',
        isUser ? 'bg-primary/5 dark:bg-primary/10' : 'bg-transparent'
      )}
    >
      <div
        className={cn(
          'flex h-8 w-8 shrink-0 items-center justify-center rounded-xl shadow-sm sm:h-9 sm:w-9',
          isUser ? 'gradient-bg text-white' : 'border border-border/60 bg-card/80 text-violet-500 backdrop-blur'
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>
      <div className="min-w-0 flex-1 overflow-hidden">
        <div className="mb-1 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
            {isUser ? 'You' : 'Nexora AI'}
          </span>
          {message.agent_used && !isUser && (
            <span className="rounded-full bg-violet-500/10 px-2 py-0.5 text-xs text-violet-500">{message.agent_used}</span>
          )}
          <div className="ml-auto flex items-center gap-1 opacity-100 sm:opacity-0 sm:transition sm:group-hover/msg:opacity-100">
            {isUser && onEdit && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={onEdit}
                className="h-7 gap-1 rounded-lg px-2 text-xs text-muted-foreground hover:text-foreground"
              >
                <Pencil className="h-3.5 w-3.5" /> Edit
              </Button>
            )}
            <CopyButton text={message.content} label="Copy" />
          </div>
        </div>
        <div className="max-w-full text-sm text-foreground sm:text-base">
          {isUser ? (
            <p className="break-words leading-relaxed">{message.content}</p>
          ) : (
            <ReactMarkdown components={markdownComponents}>{message.content}</ReactMarkdown>
          )}
        </div>
      </div>
    </div>
  )
}
