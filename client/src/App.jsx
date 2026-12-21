import { RouterProvider } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { SocketProvider } from './context/SocketContext'
import { AuthProvider } from '@/features/auth/AuthProvider'
import { router } from './router'

export default function App() {
  return (
    <AuthProvider>
      <SocketProvider>
        <RouterProvider router={router} />
        <Toaster position="bottom-right" />
      </SocketProvider>
    </AuthProvider>
  )
}