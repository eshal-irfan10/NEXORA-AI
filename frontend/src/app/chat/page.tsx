import { Suspense } from 'react'
import { ChatPage } from '@/components/chat/chat-page'

export default function Chat() {
  return (
    <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
      <ChatPage />
    </Suspense>
  )
}
