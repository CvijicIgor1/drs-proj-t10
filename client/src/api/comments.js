import { client } from './client'

const data = (response) => response.data

/** Najnoviji prvi, uz paginaciju (docs/api.md). */
export const getComments = (trailId, params, options) =>
  client.get(`/api/trails/${trailId}/comments`, { ...options, params }).then(data)

/** Bez slike ide JSON, a sa slikom multipart: podaci u `data`, fajl u `image`. */
export function createComment(trailId, payload, image) {
  let body = payload
  if (image) {
    body = new FormData()
    body.append('data', JSON.stringify(payload))
    body.append('image', image)
  }
  return client.post(`/api/trails/${trailId}/comments`, body).then(data)
}
