import { Suspense } from 'react'
import { ChatPage } from '@/components/chat/chat-page'

export default async function ChatDetail({ params }: { params: Promise<{ chatId: string }> }) {
  const { chatId } = await params
  return (
    <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
      <ChatPage conversationId={chatId} />
    </Suspense>
  )
}
