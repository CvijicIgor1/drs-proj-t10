import { useContext } from 'react'
import { SocketContextObject } from '@/context/socketContextObject.js'

export function useSocket() {
  const context = useContext(SocketContextObject)
  if (!context) {
    throw new Error('useSocket mora da se koristi unutar SocketProvider komponente.')
  }
  return context
}
