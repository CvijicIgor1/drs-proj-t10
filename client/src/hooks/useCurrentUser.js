import { useAuth } from '@/features/auth/useAuth'

/** Prijavljeni korisnik ili null. */
export function useCurrentUser() {
  return useAuth().user
}