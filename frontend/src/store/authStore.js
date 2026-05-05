import { create } from 'zustand'

export const useAuthStore = create((set) => ({
  operator: null,
  session_token: null,
  isAuthenticated: false,
  admin_token: null,
  isAdminAuthenticated: false,

  login: (operator, session_token) => set({
    operator,
    session_token,
    isAuthenticated: true
  }),

  logout: () => set({
    operator: null,
    session_token: null,
    isAuthenticated: false
  }),

  adminLogin: (admin_token) => set({
    admin_token,
    isAdminAuthenticated: true
  }),

  adminLogout: () => set({
    admin_token: null,
    isAdminAuthenticated: false
  })
}))
