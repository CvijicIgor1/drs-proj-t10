import { RouterProvider } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { SocketProvider } from './context/SocketContext'
import { AuthProvider } from '@/features/auth/AuthProvider'
import { router } from './router'

export default function App() {
  return (
    <SocketProvider>
      <AuthProvider>
        <RouterProvider router={router} />
        <Toaster position="bottom-right" />
      </AuthProvider>
    </SocketProvider>
  )
}
