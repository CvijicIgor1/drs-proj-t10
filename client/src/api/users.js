import { client } from './client'
import { getToken } from './token'

const data = (response) => response.data

/** Prijavljeni korisnik, ili null ako nema tokena. */
export const getCurrentUser = async (options) => {
  if (!getToken()) return null
  const response = await client.get('/api/users/me', options)
  return response.data
}

/** Menjaju se samo poslata polja (docs/api.md, PATCH /api/users/me). */
export const updateProfile = (payload) => client.patch('/api/users/me', payload).then(data)

/** { current_password, new_password }; pogrešna trenutna lozinka je 422, ne 401. */
export const changePassword = (payload) => client.put('/api/users/me/password', payload)

/** Slika ide kao multipart, u polju `image`. */
export const uploadAvatar = (file) => {
  const body = new FormData()
  body.append('image', file)
  return client.put('/api/users/me/avatar', body).then(data)
}

export const removeAvatar = () => client.delete('/api/users/me/avatar')

/** Moje omiljene staze, poslednje dodate prve; stavke su kao u listi staza. */
export const getFavorites = (params, options) =>
  client.get('/api/users/me/favorites', { ...options, params }).then(data)

/** Staze koje pratim, u istom obliku kao omiljene. */
export const getFollows = (params, options) =>
  client.get('/api/users/me/follows', { ...options, params }).then(data)


export const getMyRoleRequests = (options) =>
  client.get('/api/role-requests/me', options).then(data).then((response) => response.items)

export const submitRoleRequest = () => client.post('/api/role-requests').then(data)

export const getAdminRoleRequests = (params, options) =>
  client.get('/api/admin/role-requests', { ...options, params }).then(data)

export const approveRoleRequest = (id) =>
  client.post(`/api/admin/role-requests/${id}/approve`).then(data)

export const rejectRoleRequest = (id, reason) =>
  client.post(`/api/admin/role-requests/${id}/reject`, { reason }).then(data)

export const getAdminUsers = (params, options) =>
  client.get('/api/admin/users', { ...options, params }).then(data)

export const deleteAdminUser = (id) => client.delete(`/api/admin/users/${id}`)
