import { client } from './client'

export const registerUser = (data) =>
  client.post('/api/auth/register', data).then((response) => response.data)

/** Vraća { access_token, user }. */
export const loginUser = (data) =>
  client.post('/api/auth/login', data).then((response) => response.data)

export const logoutUser = () => client.post('/api/auth/logout')