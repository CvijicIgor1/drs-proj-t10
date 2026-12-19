import axios from 'axios'

/**
 * Jedini oblik greške koji stiže do komponenti.
 * - code: oznaka iz docs/api.md, ili 'network_error', 'timeout',
 *   'server_unavailable', 'canceled' i 'unknown_error' za greške koje ne
 *   dolaze od Engine-a
 * - fields: greške po poljima, u ugnježdenom obliku kao sa servera
 * - retryAfter: sekunde do sledećeg pokušaja (429)
 */
export class ApiError extends Error {
  constructor({ code, message, fields = {}, status = null, retryAfter = null }) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.fields = fields
    this.status = status
    this.retryAfter = retryAfter
  }
}

const UNAVAILABLE = 'Server trenutno nije dostupan. Pokušajte ponovo za koji minut.'

export function toApiError(error) {
  if (error instanceof ApiError) return error

  if (axios.isCancel(error)) {
    return new ApiError({ code: 'canceled', message: 'Zahtev je prekinut.' })
  }

  if (!axios.isAxiosError(error)) {
    return new ApiError({
      code: 'unknown_error',
      message: 'Došlo je do neočekivane greške.',
    })
  }

  if (!error.response) {
    if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') {
      return new ApiError({
        code: 'timeout',
        message: 'Server predugo ne odgovara. Pokušajte ponovo.',
      })
    }
    return new ApiError({
      code: 'network_error',
      message: 'Nema veze sa serverom. Proverite internet vezu i pokušajte ponovo.',
    })
  }

  const { status, data } = error.response
  const body = data?.error

  if (body?.code && body?.message) {
    return new ApiError({
      code: body.code,
      message: body.message,
      fields: body.fields ?? {},
      status,
      retryAfter: body.retry_after ?? null,
    })
  }

  // Odgovor nije od Engine-a, nego od proxy-ja (Vite ili nginx).
  if (status === 413) {
    return new ApiError({
      code: 'payload_too_large',
      message: 'Fajl je prevelik.',
      status,
    })
  }
  if (status >= 500) {
    return new ApiError({ code: 'server_unavailable', message: UNAVAILABLE, status })
  }
  return new ApiError({
    code: 'unknown_error',
    message: 'Zahtev nije uspeo.',
    status,
  })
}
