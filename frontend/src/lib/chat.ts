import type { InfiniteData } from '@tanstack/react-query'
import type { Message } from './types'

export interface MessagePage {
  /** Newest first, as the server sends them. */
  results: Message[]
  next_cursor: string | null
}

/** Add a live message. The same message can arrive twice, through the socket and the API. */
export function addMessage(data: InfiniteData<MessagePage>, message: Message): InfiniteData<MessagePage> {
  if (data.pages.some((page) => page.results.some((item) => item.id === message.id))) return data
  const [first, ...rest] = data.pages
  return { ...data, pages: [{ ...first, results: [message, ...first.results] }, ...rest] }
}

export const inReadingOrder = (data: InfiniteData<MessagePage>) => data.pages.flatMap((page) => page.results).toReversed()
