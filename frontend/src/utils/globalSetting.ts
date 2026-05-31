import api from '../api'

export async function fetchGlobalSettings() {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => {
    controller.abort()
  }, 10000)

  try {
    const result: { [key: string]: any } = await api.get('system/global', {
      params: {
        token: 'moviepilot',
      },
      signal: controller.signal,
    })
    return result.data || {}
  } catch (error) {
    console.error('Failed to fetch global settings', error)
    throw error
  } finally {
    clearTimeout(timeoutId)
  }
}
