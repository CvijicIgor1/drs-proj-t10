import { RouterProvider } from 'react-router-dom'
import { Toaster } from '@/components/ui/sonner'
import { SocketProvider } from './context/SocketContext'
import { router } from './router'

export default function App() {
  return (
    <>
      <SocketProvider>
        <RouterProvider router={router} />
        <Toaster position="bottom-right" />
      </SocketProvider>
    </>
  )
}
