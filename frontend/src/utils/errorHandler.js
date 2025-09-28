import React from "react";
import { getConfig } from "../config/config";

// Error types and centralized error handling system
export const ERROR_TYPES = {
  NETWORK: "NETWORK",
  WEBSOCKET: "WEBSOCKET",
  VALIDATION: "VALIDATION",
  SYSTEM: "SYSTEM",
  TIMEOUT: "TIMEOUT",
  UNKNOWN: "UNKNOWN",
};

export const ERROR_SEVERITY = {
  LOW: "LOW",
  MEDIUM: "MEDIUM",
  HIGH: "HIGH",
  CRITICAL: "CRITICAL",
};

// Error classification helper
export const classifyError = (error) => {
  if (!error)
    return { type: ERROR_TYPES.UNKNOWN, severity: ERROR_SEVERITY.LOW };

  const message = error.message || error.toString();
  const code = error.code || error.status;

  // Network errors
  if (
    (code >= 400 && code < 600) ||
    message.includes("fetch") ||
    message.includes("network") ||
    message.includes("connection")
  ) {
    return {
      type: ERROR_TYPES.NETWORK,
      severity: code >= 500 ? ERROR_SEVERITY.HIGH : ERROR_SEVERITY.MEDIUM,
    };
  }

  // WebSocket errors
  if (
    error.type === "websocket" ||
    message.includes("websocket") ||
    message.includes("socket")
  ) {
    return { type: ERROR_TYPES.WEBSOCKET, severity: ERROR_SEVERITY.MEDIUM };
  }

  // Timeout errors
  if (
    message.includes("timeout") ||
    message.includes("aborted") ||
    code === 408
  ) {
    return { type: ERROR_TYPES.TIMEOUT, severity: ERROR_SEVERITY.MEDIUM };
  }

  // Validation errors
  if (code >= 400 && code < 500) {
    return { type: ERROR_TYPES.VALIDATION, severity: ERROR_SEVERITY.LOW };
  }

  return { type: ERROR_TYPES.SYSTEM, severity: ERROR_SEVERITY.MEDIUM };
};

// Error message formatting
export const formatErrorMessage = (error, userFriendly = true) => {
  const { type } = classifyError(error);

  if (!userFriendly) {
    return error.message || error.toString();
  }

  switch (type) {
    case ERROR_TYPES.NETWORK:
      return "Проблема с подключением к интернету. Проверьте соединение.";
    case ERROR_TYPES.WEBSOCKET:
      return "Ошибка соединения с сервером. Переподключение...";
    case ERROR_TYPES.TIMEOUT:
      return "Превышено время ожидания. Попробуйте еще раз.";
    case ERROR_TYPES.VALIDATION:
      return "Проверьте правильность введенных данных.";
    case ERROR_TYPES.SYSTEM:
      return "Внутренняя ошибка системы. Попробуйте позже.";
    default:
      return "Произошла неизвестная ошибка. Попробуйте еще раз.";
  }
};

// Exponential backoff for retries
export const calculateRetryDelay = (
  attemptNumber,
  baseDelay = 1000,
  maxDelay = 30000
) => {
  const delay = baseDelay * Math.pow(2, attemptNumber);
  return Math.min(delay + Math.random() * 1000, maxDelay); // Add jitter
};

// Error logging with context
export const logError = (error, context = {}, level = "error") => {
  const errorInfo = {
    timestamp: new Date().toISOString(),
    error: {
      message: error.message,
      stack: error.stack,
      name: error.name,
    },
    classification: classifyError(error),
    context,
    userAgent: navigator.userAgent,
    url: window.location.href,
  };

  console[level]("Chat Widget Error:", errorInfo);

  // In production, send to error tracking service
  if (getConfig("logging.enableErrorReporting") && context.onErrorReport) {
    context.onErrorReport(errorInfo);
  }

  return errorInfo;
};

// Retry utility with exponential backoff
export const withRetry = async (
  operation,
  maxAttempts = 3,
  onRetry = null,
  shouldRetry = (error) => true
) => {
  let lastError;

  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    try {
      return await operation();
    } catch (error) {
      lastError = error;

      if (attempt === maxAttempts - 1 || !shouldRetry(error)) {
        throw error;
      }

      const delay = calculateRetryDelay(attempt);

      if (onRetry) {
        onRetry(error, attempt + 1, delay);
      }

      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }

  throw lastError;
};

// Error boundary helper
export const createErrorBoundaryHandler = (onError, fallbackComponent) => {
  return class ErrorBoundary extends React.Component {
    constructor(props) {
      super(props);
      this.state = { hasError: false, error: null };
    }

    static getDerivedStateFromError(error) {
      return { hasError: true, error };
    }

    componentDidCatch(error, errorInfo) {
      logError(error, { errorInfo, component: "ErrorBoundary" });
      if (onError) onError(error, errorInfo);
    }

    render() {
      if (this.state.hasError) {
        return (
          fallbackComponent ||
          React.createElement(
            "div",
            {
              style: { padding: "20px", textAlign: "center", color: "#666" },
            },
            "Что-то пошло не так. Попробуйте обновить страницу."
          )
        );
      }

      return this.props.children;
    }
  };
};
