import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_URL,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("token");
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export interface Job {
  id: string;
  wordpress_url: string;
  status: string;
  progress: { step: string; percent: number; message: string };
  result_url: string | null;
  report: Record<string, unknown> | null;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  email: string;
  plan: string;
}

export const auth = {
  register: (email: string, password: string) =>
    api.post<AuthResponse>("/api/auth/register", { email, password }),
  login: (email: string, password: string) =>
    api.post<AuthResponse>("/api/auth/login", { email, password }),
  me: () => api.get("/api/auth/me"),
};

export const jobs = {
  create: (wordpress_url: string, output_stack: string = "nextjs") =>
    api.post<Job>("/api/jobs/", { wordpress_url, output_stack }),
  get: (id: string) => api.get<Job>(`/api/jobs/${id}`),
  list: () => api.get<Job[]>("/api/jobs/"),
};

export default api;
