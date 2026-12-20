import { client } from './client'
import { getToken } from './token'

/** Prijavljeni korisnik, ili null ako nema tokena. */
export const getCurrentUser = async (options) => {
  if (!getToken()) return null
  const response = await client.get('/api/users/me', options)
  return response.data
}
