'use client'

import Image from 'next/image'
import { cn } from '@/lib/utils'

type LogoProps = {
  className?: string
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'hero'
  showText?: boolean
  layout?: 'vertical' | 'horizontal'
}

const SIZES = {
  xs: { w: 36, h: 36 },
  sm: { w: 44, h: 44 },
  md: { w: 72, h: 72 },
  lg: { w: 100, h: 100 },
  hero: { w: 140, h: 140 },
}

export function Logo({ className, size = 'md', showText = false, layout = 'vertical' }: LogoProps) {
  const s = SIZES[size]
  const horizontal = layout === 'horizontal'

  return (
    <div className={cn(
      'flex items-center',
      horizontal ? 'flex-row gap-3' : 'flex-col gap-2',
      className
    )}>
      <div className={cn('relative shrink-0 rounded-2xl p-1', size === 'hero' && 'glow-ring animate-float')}>
        <div className="absolute inset-0 rounded-2xl gradient-bg opacity-20 blur-md" />
        <Image
          src="/logo.png"
          alt="Nexora AI"
          width={s.w}
          height={s.h}
          className="relative rounded-xl object-contain"
          priority
        />
      </div>
      {showText && (
        <div className={horizontal ? 'text-left' : 'text-center'}>
          <p className="text-lg font-bold leading-tight">
            Nexora <span className="gradient-text">AI</span>
          </p>
          <p className="text-[11px] text-muted-foreground">Your Intelligent Development Partner</p>
        </div>
      )}
    </div>
  )
}
