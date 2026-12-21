// Veza između API klijenta i stanja prijave, bez kružnog uvoza.
let handler = null

export const setUnauthorizedHandler = (next) => {
  handler = next
}

export const notifyUnauthorized = () => handler?.()