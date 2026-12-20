import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { Controller, useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { z } from 'zod'
import { client } from '@/api/client'
import { EmptyState } from '@/components/EmptyState'
import { ErrorMessage } from '@/components/ErrorMessage'
import { SelectField, TextField } from '@/components/FormField'
import { ImagePicker } from '@/components/ImagePicker'
import { Loading } from '@/components/Loading'
import { Modal } from '@/components/Modal'
import { Pagination } from '@/components/Pagination'
import { Button } from '@/components/ui/button'

const schema = z.object({
  name: z.string().trim().min(1, 'Naziv je obavezan.'),
  difficulty: z.string().min(1, 'Izaberite težinu.'),
  description: z.string().trim().min(10, 'Opis mora imati najmanje 10 karaktera.'),
  image: z.instanceof(File, { error: 'Slika je obavezna.' }),
})

const DIFFICULTIES = [
  { value: 'laka', label: 'Laka' },
  { value: 'srednja', label: 'Srednja' },
  { value: 'zahtevna', label: 'Zahtevna' },
]

function Section({ title, children }) {
  return (
    <section className="grid grid-cols-1 gap-4">
      <h2>{title}</h2>
      {children}
    </section>
  )
}

function FormExample() {
  const { control, register, handleSubmit, reset, formState } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { name: '', difficulty: '', description: '', image: null },
  })
  const { errors } = formState

  const onSubmit = () => {
    toast.success('Forma je ispravna.')
    reset()
  }

  return (
    <form className="grid max-w-130 gap-5" onSubmit={handleSubmit(onSubmit)} noValidate>
      <TextField label="Naziv" error={errors.name?.message} {...register('name')} />
      <SelectField
        label="Težina"
        placeholder="Izaberite"
        options={DIFFICULTIES}
        error={errors.difficulty?.message}
        {...register('difficulty')}
      />
      <TextField
        label="Opis"
        multiline
        hint="Najmanje 10 karaktera."
        error={errors.description?.message}
        {...register('description')}
      />
      <Controller
        name="image"
        control={control}
        render={({ field }) => (
          <ImagePicker value={field.value} onChange={field.onChange} error={errors.image?.message} />
        )}
      />
      <Button type="submit" className="w-fit">
        Proveri formu
      </Button>
    </form>
  )
}

/** Primeri zajedničkih komponenti, samo u razvoju: /razvoj/komponente */
export function ComponentsPage() {
  const [open, setOpen] = useState(false)
  const [page, setPage] = useState(1)
  const [result, setResult] = useState(null)

  const call = (path) =>
    client.get(path).then(
      (response) => setResult({ ok: `${response.status} ${JSON.stringify(response.data)}` }),
      (error) => setResult({ error }),
    )

  return (
    <div className="grid grid-cols-1 gap-10">
      <h1>Zajedničke komponente</h1>

      <Section title="Dugmad">
        <div className="flex flex-wrap gap-3">
          <Button>Glavno</Button>
          <Button variant="outline">Sporedno</Button>
          <Button variant="destructive">Obriši</Button>
          <Button loading>Čuvanje</Button>
          <Button disabled>Onemogućeno</Button>
        </div>
        <div className="flex w-fit flex-wrap gap-3 rounded-2xl bg-forest p-5">
          <Button variant="light">Glavno na fotografiji</Button>
          <Button variant="glass">Sporedno na fotografiji</Button>
        </div>
      </Section>

      <Section title="Forma">
        <FormExample />
      </Section>

      <Section title="Modal i poruke">
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => setOpen(true)}>Otvori modal</Button>
          <Button variant="outline" onClick={() => toast.success('Sačuvano.')}>
            Uspeh
          </Button>
          <Button variant="outline" onClick={() => toast.error('Čuvanje nije uspelo.')}>
            Greška
          </Button>
        </div>
        <Modal
          open={open}
          onClose={() => setOpen(false)}
          title="Obrisati stazu?"
          description="Ova radnja ne može da se poništi."
          footer={
            <>
              <Button variant="outline" onClick={() => setOpen(false)}>
                Odustani
              </Button>
              <Button variant="destructive" onClick={() => toast.info('Ovo je samo primer.')}>
                Obriši
              </Button>
            </>
          }
        />
      </Section>

      <Section title="API pozivi">
        <div className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={() => call('/api/health')}>
            /api/health
          </Button>
          <Button variant="outline" onClick={() => call('/api/users/me')}>
            Bez prijave (401)
          </Button>
          <Button variant="outline" onClick={() => call('/api/ne-postoji')}>
            Nepostojeća ruta (404)
          </Button>
        </div>
        {result?.ok && <p>{result.ok}</p>}
        {result?.error && <ErrorMessage error={result.error} />}
      </Section>

      <Section title="Paginacija">
        <Pagination page={page} perPage={10} total={123} onPageChange={setPage} />
      </Section>

      <Section title="Učitavanje i prazno stanje">
        <Loading />
        <EmptyState title="Još nema staza" description="Prva staza koju dodate pojaviće se ovde." />
      </Section>
    </div>
  )
}
