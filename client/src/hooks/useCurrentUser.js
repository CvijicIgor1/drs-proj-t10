import { getCurrentUser } from '@/api/users'
import { useApi } from './useApi'

/** Prijavljeni korisnik ili null. Kad #6 napravi AuthContext, čita se odatle. */
export function useCurrentUser() {
  return useApi(getCurrentUser).data
}
