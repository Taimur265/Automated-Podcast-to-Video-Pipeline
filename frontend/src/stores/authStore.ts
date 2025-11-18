import { create } from 'zustand'
import { authApi } from '../lib/api'

interface User {
  id: number
  email: string
  full_name?: string
  subscription_tier: string
  episodes_processed: number
  monthly_limit: number
}

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, fullName?: string) => Promise<void>
  logout: () => void
  loadUser: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem('token'),
  isAuthenticated: !!localStorage.getItem('token'),
  isLoading: false,

  login: async (email: string, password: string) => {
    set({ isLoading: true })
    try {
      const response = await authApi.login(email, password)
      const token = response.data.access_token
      localStorage.setItem('token', token)
      set({ token, isAuthenticated: true })

      // Load user data
      const userResponse = await authApi.me()
      set({ user: userResponse.data, isLoading: false })
    } catch (error) {
      set({ isLoading: false })
      throw error
    }
  },

  register: async (email: string, password: string, fullName?: string) => {
    set({ isLoading: true })
    try {
      await authApi.register(email, password, fullName)
      // Auto login after registration
      const response = await authApi.login(email, password)
      const token = response.data.access_token
      localStorage.setItem('token', token)
      set({ token, isAuthenticated: true })

      const userResponse = await authApi.me()
      set({ user: userResponse.data, isLoading: false })
    } catch (error) {
      set({ isLoading: false })
      throw error
    }
  },

  logout: () => {
    localStorage.removeItem('token')
    set({ user: null, token: null, isAuthenticated: false })
  },

  loadUser: async () => {
    const token = localStorage.getItem('token')
    if (!token) return

    try {
      const response = await authApi.me()
      set({ user: response.data, isAuthenticated: true })
    } catch {
      localStorage.removeItem('token')
      set({ user: null, token: null, isAuthenticated: false })
    }
  },
}))
