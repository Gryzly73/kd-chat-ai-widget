/**
 * Development-specific configuration overrides
 */

export const developmentConfig = {
  websocket: {
    development: {
      ws: "ws://localhost:8080/api/v1",
      wss: "wss://localhost:8080/api/v1",
    },
  },

  analytics: {
    enabled: false, // Disable analytics in development
  },

  security: {
    enableCSP: false,
    maxMessageLength: 2000, // More lenient in development
    rateLimit: {
      messages: 50,
      window: 60000,
    },
  },

  logging: {
    level: "debug",
    enableConsole: true,
    enableErrorReporting: false,
  },

  // Development-specific features
  debug: {
    enableDebugPanel: true,
    logWebSocketMessages: true,
    showPerformanceMetrics: true,
  },
};

export default developmentConfig;
