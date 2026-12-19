export const MAX_IMAGE_SIZE = 5 * 1024 * 1024
export const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']

const ascii = (bytes, from, to) => String.fromCharCode(...bytes.slice(from, to))

// Tip čitamo iz sadržaja, jer preimenovan fajl (npr. virus.exe -> slika.png)
// pregledač prijavljuje kao sliku.
function detectType(bytes) {
  if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'image/jpeg'
  if (bytes[0] === 0x89 && ascii(bytes, 1, 8) === 'PNG\r\n\x1a\n') return 'image/png'
  if (ascii(bytes, 0, 4) === 'RIFF' && ascii(bytes, 8, 12) === 'WEBP') return 'image/webp'
  return null
}

/** Vraća poruku o grešci ili null ako je slika ispravna. */
export async function validateImage(file) {
  if (!IMAGE_TYPES.includes(file.type)) {
    return 'Dozvoljene su samo JPEG, PNG i WebP slike.'
  }
  if (file.size > MAX_IMAGE_SIZE) {
    return 'Slika može imati najviše 5 MB.'
  }
  try {
    const bytes = new Uint8Array(await file.slice(0, 12).arrayBuffer())
    if (!detectType(bytes)) return 'Fajl nije ispravna JPEG, PNG ili WebP slika.'
  } catch {
    return 'Fajl ne može da se pročita. Izaberite ga ponovo.'
  }
  return null
}
