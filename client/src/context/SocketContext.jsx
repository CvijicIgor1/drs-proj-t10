import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { io } from 'socket.io-client'
import { getToken } from '@/api/token'
import { SocketContextObject } from './socketContextObject.js'

export function SocketProvider({ children }) {
  const socketRef = useRef(null)
  const [socket, setSocket] = useState(null)
  const [isConnected, setIsConnected] = useState(false)

  const connectSocket = useCallback((token) => {
    if (!token) return

    let currentSocket = socketRef.current
    if (!currentSocket) {
      currentSocket = io('/', {
        path: '/socket.io',
        transports: ['websocket'],
        autoConnect: false,
        reconnection: true,
      })
      currentSocket.on('connect', () => setIsConnected(true))
      currentSocket.on('disconnect', () => setIsConnected(false))
      socketRef.current = currentSocket
      setSocket(currentSocket)
    }

    const tokenChanged = currentSocket.auth?.token !== token
    currentSocket.auth = { token }
    if (currentSocket.connected && tokenChanged) currentSocket.disconnect()
    if (!currentSocket.connected) currentSocket.connect()
  }, [])

  const disconnectSocket = useCallback(() => {
    const currentSocket = socketRef.current
    if (!currentSocket) return

    currentSocket.auth = {}
    currentSocket.disconnect()
    setIsConnected(false)
  }, [])

  useEffect(() => {
    const token = getToken()
    if (token) connectSocket(token)

    return disconnectSocket
  }, [connectSocket, disconnectSocket])

  const value = useMemo(
    () => ({ socket, isConnected, connectSocket, disconnectSocket }),
    [socket, isConnected, connectSocket, disconnectSocket],
  )

  return <SocketContextObject.Provider value={value}>{children}</SocketContextObject.Provider>
}
