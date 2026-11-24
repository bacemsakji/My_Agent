// API service layer for SAKJI AI backend
const API_BASE = import.meta.env.VITE_API_URL || (typeof window !== 'undefined' && window.location.origin.startsWith('http') ? window.location.origin : 'http://localhost:8888');

// Token storage
const TOKEN_KEY = 'sakji_token';

export const getToken = (): string | null => localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);

// Auth header helper
const authHeaders = (): HeadersInit => {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
};

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...options.headers,
    },
  });

  if (response.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }

  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || `HTTP ${response.status}`);
  }

  return response.json();
}

// --- Auth ---
export async function login(username: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username, password });
  const resp = await fetch(`${API_BASE}/api/auth/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: form.toString(),
  });
  if (!resp.ok) throw new Error('Invalid credentials');
  const data = await resp.json();
  setToken(data.access_token);
  return data.access_token;
}

export async function getMe(): Promise<{ username: string }> {
  return request('/api/auth/me');
}

// --- Health ---
export async function getHealth(): Promise<any> {
  return request('/api/health');
}

// --- Conversations ---
export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export async function listConversations(): Promise<Conversation[]> {
  return request('/api/conversations');
}

export async function createConversation(title?: string): Promise<Conversation> {
  return request('/api/conversations', {
    method: 'POST',
    body: JSON.stringify({ title: title || 'New Conversation' }),
  });
}

export async function deleteConversation(id: number): Promise<void> {
  await request(`/api/conversations/${id}`, { method: 'DELETE' });
}

export interface Message {
  id: number;
  role: 'user' | 'assistant' | 'tool';
  content: string;
  tool_calls?: any[];
  tool_results?: any[];
  created_at: string;
}

export async function getMessages(convId: number): Promise<Message[]> {
  return request(`/api/conversations/${convId}/messages`);
}

// --- Chat (REST) ---
export async function sendChat(message: string, conversationId?: number): Promise<any> {
  return request('/api/chat', {
    method: 'POST',
    body: JSON.stringify({ message, conversation_id: conversationId }),
  });
}

// --- System ---
export async function getSystemInfo(): Promise<any> {
  return request('/api/system/info');
}

export async function getScreenshot(): Promise<any> {
  return request('/api/screenshot');
}

export async function activateEmergencyStop(): Promise<any> {
  return request('/api/system/emergency-stop', { method: 'POST' });
}

export async function resetEmergencyStop(): Promise<any> {
  return request('/api/system/reset-stop', { method: 'POST' });
}

// --- Settings ---
export async function getSettings(): Promise<any> {
  return request('/api/settings');
}

// --- Activity ---
export async function getActivity(limit = 100): Promise<any[]> {
  return request(`/api/activity?limit=${limit}`);
}

// --- WebSocket ---
export function createChatWebSocket(token: string): WebSocket {
  const wsBase = API_BASE.replace(/^http/, 'ws');
  return new WebSocket(`${wsBase}/ws/chat?token=${encodeURIComponent(token)}`);
}
