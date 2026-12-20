import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { ForestScene } from '@/features/home/ForestScene'

export function HomePage() {
  return (
    <section className="relative min-h-[max(620px,calc(100dvh-90px))] bg-forest pt-18 text-white">
      <ForestScene />
      <div className="page-width relative pt-10 pb-12 lg:pt-[clamp(40px,16vh,150px)]">
        <div className="lg:ml-auto lg:w-[min(47%,560px)]">
          <h1 className="animate-rise text-[clamp(40px,4.6vw,64px)] leading-[1.04] [animation-delay:100ms] sm:text-[clamp(40px,4.6vw,64px)]">
            Pronađi stazu do vrha
          </h1>
          <p className="mt-4.5 max-w-[34ch] animate-rise text-xl font-medium [animation-delay:250ms]">
            Staze koje su prošli i ocenili drugi planinari.
          </p>
          <div className="mt-7 flex animate-rise flex-wrap gap-3 [animation-delay:400ms]">
            <Button asChild variant="light">
              <Link to="/staze" viewTransition>
                Pogledaj staze
              </Link>
            </Button>
            <Button asChild variant="glass">
              <Link to="/registracija" viewTransition>
                Napravi nalog
              </Link>
            </Button>
          </div>
        </div>
      </div>
    </section>
  )
}
