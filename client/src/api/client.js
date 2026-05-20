import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

// withCredentials: true is required for the browser to send httpOnly cookies
// cross-origin (frontend on :5173, backend on :8000).
// Without this, cookies are silently dropped on every request.
export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: { "Content-Type": "application/json" },
  withCredentials: true,
});

function parseError(error) {
  const detail = error.response?.data?.detail;
  const validationErrors = error.response?.data?.errors;
  if (Array.isArray(validationErrors)) {
    return validationErrors
      .map((issue) => {
        const field = issue.loc?.[issue.loc.length - 1];
        return field ? `${field}: ${issue.msg}` : issue.msg;
      })
      .join(" ");
  }
  return detail || error.message || "Request failed";
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const isAuthEndpoint = originalRequest.url?.includes("/auth/");

    // On 401, silently call /auth/refresh (browser sends refresh_token cookie automatically).
    // The server sets a new access_token cookie in the response, then we retry.
    if (error.response?.status === 401 && !originalRequest._retried && !isAuthEndpoint) {
      originalRequest._retried = true;
      try {
        await apiClient.post("/auth/refresh");
        return apiClient(originalRequest);
      } catch {
        const { useAuthStore } = await import("../stores/authStore");
        useAuthStore.getState().logout();
      }
    }

    return Promise.reject(new Error(parseError(error)));
  },
);

export const api = {
  async login(payload) {
    const response = await apiClient.post("/auth/login", payload);
    return response.data;
  },
  async register(payload) {
    const response = await apiClient.post("/auth/register", payload);
    return response.data;
  },
  async logout() {
    await apiClient.post("/auth/logout");
  },
  async getCurrentUser() {
    const response = await apiClient.get("/auth/me");
    return response.data;
  },
  async getTasks() {
    const response = await apiClient.get("/tasks");
    return response.data;
  },
  async createTask(payload) {
    const response = await apiClient.post("/tasks", payload);
    return response.data;
  },
  async updateTask(taskId, payload) {
    const response = await apiClient.put(`/tasks/${taskId}`, payload);
    return response.data;
  },
  async deleteTask(taskId) {
    await apiClient.delete(`/tasks/${taskId}`);
    return null;
  },
  async getUsers() {
    const response = await apiClient.get("/users");
    return response.data;
  },
};
