import { client } from './client'

export const getHealth = (options) =>
  client.get('/api/health', options).then((response) => response.data)
