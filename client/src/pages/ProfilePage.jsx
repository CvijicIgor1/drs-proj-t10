import { PageSection } from '@/components/PageSection'
import { AvatarSection } from '@/features/profile/AvatarSection'
import { PasswordForm } from '@/features/profile/PasswordForm'
import { ProfileForm } from '@/features/profile/ProfileForm'
import { RoleRequestSection } from '@/features/profile/RoleRequestSection'
import { useCurrentUser } from '@/hooks/useCurrentUser'

export function ProfilePage() {
  // Stranica je iza ProtectedRoute-a, pa korisnik postoji.
  const user = useCurrentUser()

  return (
    <div className="grid gap-10">
      <h1>Moj profil</h1>
      <PageSection title="Slika profila">
        <AvatarSection user={user} />
      </PageSection>
      <PageSection title="Podaci">
        <ProfileForm user={user} />
      </PageSection>
      <PageSection title="Promena lozinke">
        <PasswordForm />
      </PageSection>
      <RoleRequestSection user={user} />
    </div>
  )
}
