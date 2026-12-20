import { client } from './client'

const data = (response) => response.data

/** params: q, massif_id, difficulty, type, author_id, sort, page, per_page (docs/api.md) */
export const getTrails = (params, options) =>
  client.get('/api/trails', { ...options, params }).then(data)

export const getTrail = (id, options) => client.get(`/api/trails/${id}`, options).then(data)

export const deleteTrail = (id) => client.delete(`/api/trails/${id}`)

export const getMassifs = (options) =>
  client.get('/api/massifs', options).then((response) => response.data.items)
