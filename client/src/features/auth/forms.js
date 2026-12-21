/**
 * Greške sa servera po poljima postaju greške pored tih polja.
 * Vraća true ako je bar jedna prikazana.
 */
export function applyServerErrors(error, setError, fieldNames) {
  let shown = false
  for (const [name, message] of Object.entries(error.fields ?? {})) {
    if (fieldNames.includes(name) && typeof message === 'string') {
      setError(name, { type: 'server', message })
      shown = true
    }
  }
  return shown
}