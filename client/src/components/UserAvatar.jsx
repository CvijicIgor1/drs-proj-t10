import { cn } from 'cn'

const SIZES = {
  sm: 'size-8 text-sm',
  md: 'size-11 text-base',
  lg: 'size-24 text-3xl',
}

/** Krug sa slikom korisnika, ili sa inicijalima kad slike nema. */
export function UserAvatar({ user, size = 'md', className }) {
  const initials = `${user.first_name?.[0] ?? ''}${user.last_name?.[0] ?? ''}`.toUpperCase()

  return (
    <span
      className={cn(
        'inline-grid shrink-0 place-items-center overflow-hidden rounded-full bg-secondary font-extrabold text-secondary-foreground select-none',
        SIZES[size],
        className,
      )}
    >
      {user.image_url ? (
        <img src={user.image_url} alt="" className="size-full object-cover" />
      ) : (
        <span aria-hidden="true">{initials}</span>
      )}
    </span>
  )
}