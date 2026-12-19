import axios from 'axios'
import { toApiError } from './errors'
import { getToken } from './token'

// Svi REST pozivi idu kroz ovu instancu. Adresa je relativna, pa zahteve
// Engine-u prosleđuje Vite (razvoj) odnosno nginx.
export const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 15000,
})

client.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.set('Authorization', `Bearer ${token}`)
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(toApiError(error)),
)
