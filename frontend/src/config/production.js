/**
 * Production-specific configuration overrides
 * This file contains settings that should be different in production
 */

export const productionConfig = {
  websocket: {
    production: {
      ws: "ws://localhost:8080/api/v1",
      wss: "wss://localhost:8080/api/v1",
      //   ws: "ws://your-domain.com/api/v1",
      //   wss: "wss://your-domain.com/api/v1",
    },
  },

  analytics: {
    enabled: true,
    trackingId: "GA-XXXXXXXXX", // Replace with actual Google Analytics ID
    yandexMetricaId: "XXXXXXXX", // Replace with actual Yandex Metrica ID
  },

  security: {
    enableCSP: true,
    maxMessageLength: 500, // Stricter limit in production
    rateLimit: {
      messages: 5,
      window: 60000, // 1 minute
    },
  },

  logging: {
    level: "warn",
    enableConsole: false,
    enableErrorReporting: true,
    errorReportingUrl: "https://localhost:8080/api/errors",
    // errorReportingUrl: "https://your-domain.com/api/errors",
  },
};

export default productionConfig;
