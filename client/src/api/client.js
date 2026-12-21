import axios from 'axios'
import { toApiError } from './errors'
import { notifyUnauthorized } from './session'
import { getToken } from './token'

// Svi REST pozivi idu kroz ovu instancu. Adresa je relativna, pa zahteve
// Engine-u prosleđuje Vite (razvoj) odnosno nginx.
export const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 15000,
})

// 401 na ovim adresama ne znači da je prijava istekla: na prijavi je to pogrešan
// imejl ili lozinka, a odjava ionako briše lokalne podatke.
const AUTH_URLS = ['/api/auth/login', '/api/auth/logout']

client.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.set('Authorization', `Bearer ${token}`)
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const apiError = toApiError(error)
    const url = error.config?.url ?? ''
    if (apiError.status === 401 && !AUTH_URLS.some((path) => url.includes(path))) {
      notifyUnauthorized()
    }
    return Promise.reject(apiError)
  },
)