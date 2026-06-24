'use client'

import { useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { Logo } from '@/components/layout/logo'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAuth } from '@/hooks/use-auth'
import { useTheme } from '@/hooks/use-theme'
import { Sun, Moon, Sparkles } from 'lucide-react'

export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const { dark, toggle } = useTheme()
  const router = useRouter()

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
      sessionStorage.setItem('nexora-welcome', '1')
      router.push('/chat')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally { setLoading(false) }
  }

  return (
    <div className="page-gradient relative flex min-h-screen items-center justify-center p-4">
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-20 top-20 h-72 w-72 rounded-full bg-blue-500/10 blur-3xl" />
        <div className="absolute -right-20 bottom-20 h-72 w-72 rounded-full bg-violet-500/10 blur-3xl" />
      </div>
      <Button variant="ghost" size="icon" className="absolute right-4 top-4 z-10" onClick={toggle}>
        {dark ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
      </Button>
      <Card className="glass-card relative z-10 w-full max-w-md">
        <CardHeader className="text-center pb-2">
          <Logo size="lg" className="mx-auto mb-2" />
          <CardTitle className="text-2xl">Welcome back</CardTitle>
          <p className="flex items-center justify-center gap-1 text-sm text-muted-foreground">
            <Sparkles className="h-3.5 w-3.5 text-violet-500" />
            Your Intelligent Development Partner
          </p>
        </CardHeader>
        <CardContent>
          {error && <div className="mb-4 rounded-lg bg-red-500/10 p-3 text-sm text-red-600 dark:text-red-400">{error}</div>}
          <form onSubmit={submit} className="space-y-4">
            <div>
              <label className="text-sm font-medium">Email</label>
              <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required className="mt-1 bg-background/50" />
            </div>
            <div>
              <label className="text-sm font-medium">Password</label>
              <Input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required className="mt-1 bg-background/50" />
            </div>
            <Button type="submit" className="w-full gradient-bg border-0 shadow-lg shadow-primary/25" disabled={loading}>
              {loading ? 'Signing in...' : 'Sign In'}
            </Button>
          </form>
          <p className="mt-4 text-center text-sm text-muted-foreground">
            No account? <Link href="/register" className="gradient-text font-medium hover:underline">Create one</Link>
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
