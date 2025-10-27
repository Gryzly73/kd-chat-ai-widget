/**
 * Configuration settings for Chat AI Widget
 * Centralized place for all environment-dependent settings
 */

// Detect environment
const isDevelopment =
  typeof window !== "undefined" &&
  (window.location.hostname === "localhost" ||
    window.location.hostname === "127.0.0.1");

const isProduction = !isDevelopment;

// Env overrides for full websocket URL (can be with or without protocol)
const envWsRaw = process.env.REACT_APP_BACKEND_URL_WS || null;
const envWssRaw = process.env.REACT_APP_BACKEND_URL_WSS || null;

// Ensure websocket URL has proper protocol (ws/wss) when raw value provided
function ensureWsProtocol(raw, secure = false) {
  if (!raw) return null;
  if (raw.startsWith("ws://") || raw.startsWith("wss://")) return raw;
  return `${secure ? "wss" : "ws"}://${raw}`;
}

// Base configuration
const config = {
  // Environment detection
  environment: isDevelopment ? "development" : "production",
  isDevelopment,
  isProduction,

  // API Settings
  api: {
    version: "v1",
    timeout: 15000,
    retryAttempts: 3,
    retryDelay: 1000,
  },

  // WebSocket URLs
  websocket: {
    development: {
      // Use explicit .env urls if provided. Expected values:
      // REACT_APP_BACKEND_URL_WS=localhost:8000/api/v1
      // or full URL REACT_APP_BACKEND_URL_WS=ws://localhost:8000/api/v1
      ws: ensureWsProtocol(envWsRaw, false) || "ws://localhost:8000/api/v1",
      wss: ensureWsProtocol(envWssRaw, true) || "wss://localhost:8000/api/v1",
    },
    production: {
      // Prefer .env overrides in production; otherwise use current host with
      // its protocol/port, falling back to localhost:8080 when no host is
      // available (e.g., server-side rendering or container without window).
      ws: (function () {
        if (typeof window !== "undefined") {
          return window.location.protocol === "https:"
            ? ensureWsProtocol(envWssRaw, true) ||
                `wss://${window.location.host}/api/v1`
            : ensureWsProtocol(envWsRaw, false) ||
                `ws://${window.location.host}/api/v1`;
        }
        return (
          ensureWsProtocol(envWsRaw, false) || "ws://localhost:8080/api/v1"
        );
      })(),
      wss: (function () {
        if (typeof window !== "undefined") {
          return window.location.protocol === "https:"
            ? ensureWsProtocol(envWssRaw, true) ||
                `wss://${window.location.host}/api/v1`
            : ensureWsProtocol(envWsRaw, false) ||
                `ws://${window.location.host}/api/v1`;
        }
        return (
          ensureWsProtocol(envWssRaw, true) || "wss://localhost:8080/api/v1"
        );
      })(),
    },
  },

  // Widget Settings
  widget: {
    position: "bottom-right",
    theme: "default",
    language: "ru",
    autoRetry: true,
    enableAnalytics: true,
    cookieExpireDays: 7,
  },

  // Logging Settings
  logging: {
    level: isDevelopment ? "debug" : "error",
    enableConsole: isDevelopment,
    enableErrorReporting: isProduction,
  },

  // Security Settings
  security: {
    enableCSP: isProduction,
    maxMessageLength: 1000,
    rateLimit: {
      messages: 10,
      window: 60000, // 1 minute
    },
  },

  // Analytics Settings
  analytics: {
    enabled: isProduction,
    trackingId: null, // Set in production
    events: {
      widgetInit: "widget_initialized",
      messagesSent: "message_sent",
      messagesReceived: "message_received",
      errors: "widget_error",
    },
  },
};

// Get backend WebSocket URL based on current protocol and environment
export function getBackendUrl() {
  const currentConfig = config.websocket[config.environment];

  if (typeof window !== "undefined") {
    return window.location.protocol === "https:"
      ? currentConfig.wss
      : currentConfig.ws;
  }

  return currentConfig.ws;
}

// Get backend HTTP API URL
export function getApiUrl(endpoint = "") {
  const wsUrl = getBackendUrl();
  // Convert WebSocket URL to HTTP URL
  const httpUrl = wsUrl
    .replace("ws://", "http://")
    .replace("wss://", "https://");
  return `${httpUrl}${endpoint}`;
}

// Get configuration value with optional fallback
export function getConfig(path, fallback = null) {
  return path.split(".").reduce((obj, key) => obj?.[key], config) ?? fallback;
}

// Update configuration (useful for runtime overrides)
export function updateConfig(path, value) {
  const keys = path.split(".");
  const lastKey = keys.pop();
  const target = keys.reduce(
    (obj, key) => (obj[key] = obj[key] || {}),
    config
  );
  target[lastKey] = value;
}

// Validate required configuration
export function validateConfig() {
  const required = ["api.version", "widget.position", "widget.language"];

  const missing = required.filter((path) => getConfig(path) === null);

  if (missing.length > 0) {
    throw new Error(`Missing required configuration: ${missing.join(", ")}`);
  }
}

export default config;
