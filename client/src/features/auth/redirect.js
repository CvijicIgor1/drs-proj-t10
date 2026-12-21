/** Adresa na koju se ide posle prijave: stranica koju je korisnik tražio, ili početna. */
export const redirectPath = (from) =>
  from ? `${from.pathname}${from.search}${from.hash}` : '/'