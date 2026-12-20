import { useContext } from 'react'
import { SocketContext } from '@/context/socketContext'

export function useSocket() {
  const context = useContext(SocketContext)
  if (!context) {
    throw new Error('useSocket mora da se koristi unutar SocketProvider komponente.')
  }
  return context
}
