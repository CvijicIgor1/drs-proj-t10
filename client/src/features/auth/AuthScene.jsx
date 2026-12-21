import { Logo } from '@/components/Logo'
import { ForestScene } from '@/features/home/ForestScene'

/** Okvir za prijavu i registraciju: bela kartica (do 460 px) preko fotografije šume. */
export function AuthScene({ title, children }) {
  return (
    <section className="relative min-h-[max(620px,calc(100dvh-90px))] bg-forest pt-18">
      <ForestScene />
      <div className="page-width relative flex justify-center pt-6 pb-12 lg:justify-end lg:pt-[clamp(24px,6vh,64px)]">
        <div className="w-full max-w-115 rounded-2xl bg-background p-6 text-foreground shadow-float sm:p-8">
          <h1 className="mb-6 flex items-center gap-3 text-[28px]">
            <span className="text-primary">
              <Logo size={40} />
            </span>
            {title}
          </h1>
          {children}
        </div>
      </div>
    </section>
  )
}