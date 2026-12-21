import { client } from './client'

const data = (response) => response.data

/** params: q, massif_id, difficulty, type, author_id, sort, page, per_page (docs/api.md) */
export const getTrails = (params, options) =>
  client.get('/api/trails', { ...options, params }).then(data)

export const getTrail = (id, options) => client.get(`/api/trails/${id}`, options).then(data)

export const deleteTrail = (id) => client.delete(`/api/trails/${id}`)

export const getMassifs = (options) =>
  client.get('/api/massifs', options).then((response) => response.data.items)

// Slika ide kao multipart: JSON sa podacima u polju `data`, fajl u `image` (docs/api.md).
function trailBody(payload, image) {
  if (!image) return payload
  const body = new FormData()
  body.append('data', JSON.stringify(payload))
  body.append('image', image)
  return body
}

export const createTrail = (payload, image) =>
  client.post('/api/trails', trailBody(payload, image)).then(data)

/** Bez nove slike ostaje stara. */
export const updateTrail = (id, payload, image) =>
  client.put(`/api/trails/${id}`, trailBody(payload, image)).then(data)
