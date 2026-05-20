import { create } from "zustand";

import { api } from "../api/client";

const STORAGE_KEY = "primetrade-user";

// Only the non-sensitive user profile is persisted to localStorage.
// Tokens never touch localStorage - they live in httpOnly cookies managed by the browser.
const storedUser = (() => {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
  } catch {
    return null;
  }
})();

export const useAuthStore = create((set, get) => ({
  user: storedUser,
  loading: false,

  _persistUser(user) {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
  },

  async login(payload) {
    set({ loading: true });
    try {
      const response = await api.login(payload);
      // Server sets access_token and refresh_token as httpOnly cookies.
      // We only receive the user profile in the response body.
      set({ user: response.user, loading: false });
      get()._persistUser(response.user);
      return response;
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  async register(payload) {
    set({ loading: true });
    try {
      const response = await api.register(payload);
      set({ user: response.user, loading: false });
      get()._persistUser(response.user);
      return response;
    } catch (error) {
      set({ loading: false });
      throw error;
    }
  },

  async hydrateUser() {
    // Called on app load to verify the access_token cookie is still valid
    // and sync the user profile. If the cookie is expired, the interceptor
    // will attempt a silent refresh via the refresh_token cookie first.
    try {
      const user = await api.getCurrentUser();
      set({ user });
      get()._persistUser(user);
      return user;
    } catch {
      get().logout();
      return null;
    }
  },

  async logout() {
    // Server revokes the refresh token JTI and deletes both cookies via Set-Cookie headers.
    try {
      await api.logout();
    } catch {}
    localStorage.removeItem(STORAGE_KEY);
    set({ user: null, loading: false });
  },
}));
