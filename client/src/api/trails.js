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

/** { rating, rating_avg, rating_count }; autor ne može da oceni svoju stazu (403). */
export const rateTrail = (id, value) =>
  client.put(`/api/trails/${id}/rating`, { value }).then(data)

/** { is_favorite, favorites_count } */
export const setFavorite = (id, on) => {
  const url = `/api/trails/${id}/favorite`
  return (on ? client.put(url) : client.delete(url)).then(data)
}

/** { is_following } */
export const setFollowing = (id, on) => {
  const url = `/api/trails/${id}/follow`
  return (on ? client.put(url) : client.delete(url)).then(data)
}
