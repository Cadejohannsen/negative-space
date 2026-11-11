import axios, { AxiosError } from 'axios';
import type {
  DailyPrediction,
  DailyPredictionsResponse,
  HistoryResponse,
  MarketOverview,
  ModelsResponse,
  PredictResponse,
  Preferences,
  Quote,
  QuotesResponse,
  SearchResult,
  TrackRecord,
  User,
} from '../types';

// Empty base URL means "same origin": Vite proxies /api in development and
// FastAPI serves the built site in production, so session cookies just work.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 60000,
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

type Detail = string | { msg: string; loc?: (string | number)[] }[] | undefined;

function describe(detail: Detail): string | undefined {
  if (!detail) return undefined;
  if (typeof detail === 'string') return detail;
  return detail
    .map((d) => {
      const field = d.loc?.[d.loc.length - 1];
      const msg = d.msg.replace(/^Value error, /, '');
      return field && typeof field === 'string' && !['body', 'query'].includes(field) ? `${field.replace(/_/g, ' ')}: ${msg}` : msg;
    })
    .join('. ');
}

api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: Detail }>) => {
    if (error.response) {
      const message = describe(error.response.data?.detail) || `Request failed (${error.response.status})`;
      return Promise.reject(new ApiError(message, error.response.status));
    }
    if (error.code === 'ECONNABORTED') return Promise.reject(new ApiError('The request timed out. Please try again.', 0));
    return Promise.reject(new ApiError('Cannot reach the MarketMag server. Is the backend running?', 0));
  },
);

export function errorMessage(err: unknown, fallback = 'Something went wrong.'): string {
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

export const apiClient = {
  async healthCheck(): Promise<{ status: string }> {
    return (await api.get('/api/health')).data;
  },

  // ------------------------------------------------------------- market data
  async getModels(): Promise<ModelsResponse> {
    return (await api.get('/api/models')).data;
  },
  async getHistory(ticker: string, period = '1y', interval = '1d'): Promise<HistoryResponse> {
    return (await api.get('/api/history', { params: { ticker, period, interval } })).data;
  },
  async getQuote(ticker: string): Promise<Quote> {
    return (await api.get(`/api/quote/${encodeURIComponent(ticker)}`)).data;
  },
  async getQuotes(tickers: string[]): Promise<QuotesResponse> {
    return (await api.get('/api/quotes', { params: { tickers: tickers.join(',') } })).data;
  },
  async search(q: string): Promise<SearchResult[]> {
    return (await api.get('/api/search', { params: { q } })).data.results;
  },
  async getMarketOverview(): Promise<MarketOverview> {
    return (await api.get('/api/market/overview')).data;
  },
  async getPrediction(ticker: string, horizon = 7, model = 'random_forest'): Promise<PredictResponse> {
    return (await api.get('/api/predict', { params: { ticker, horizon, model } })).data;
  },

  // ------------------------------------------------------------- daily AI predictions
  async getDailyPredictions(): Promise<DailyPredictionsResponse> {
    return (await api.get('/api/predictions/daily')).data;
  },
  async getTrackRecord(): Promise<TrackRecord> {
    return (await api.get('/api/predictions/track-record')).data;
  },
  async getTickerPredictions(ticker: string): Promise<DailyPrediction[]> {
    return (await api.get(`/api/predictions/ticker/${encodeURIComponent(ticker)}`)).data;
  },
  async refreshDailyPredictions(): Promise<{ started: boolean; reason?: string }> {
    return (await api.post('/api/predictions/refresh')).data;
  },

  // ------------------------------------------------------------- auth
  async me(): Promise<User> {
    return (await api.get('/api/auth/me')).data;
  },
  async register(email: string, password: string, display_name: string, preferences?: Preferences): Promise<User> {
    return (await api.post('/api/auth/register', { email, password, display_name, preferences })).data;
  },
  async login(email: string, password: string): Promise<User> {
    return (await api.post('/api/auth/login', { email, password })).data;
  },
  async logout(): Promise<void> {
    await api.post('/api/auth/logout');
  },
  async updateProfile(body: { display_name?: string; email?: string; current_password?: string }): Promise<User> {
    return (await api.patch('/api/auth/me', body)).data;
  },
  async changePassword(current_password: string, new_password: string): Promise<void> {
    await api.post('/api/auth/change-password', { current_password, new_password });
  },
  async deleteAccount(password: string): Promise<void> {
    await api.delete('/api/auth/me', { data: { password } });
  },

  // ------------------------------------------------------------- user data
  async getPreferences(): Promise<Preferences> {
    return (await api.get('/api/preferences')).data;
  },
  async savePreferences(prefs: Preferences): Promise<Preferences> {
    return (await api.put('/api/preferences', prefs)).data;
  },
  async getWatchlist(): Promise<string[]> {
    return (await api.get('/api/watchlist')).data.tickers;
  },
  async addToWatchlist(ticker: string): Promise<string[]> {
    return (await api.post('/api/watchlist', { ticker })).data.tickers;
  },
  async removeFromWatchlist(ticker: string): Promise<string[]> {
    return (await api.delete(`/api/watchlist/${encodeURIComponent(ticker)}`)).data.tickers;
  },
};

export default api;
