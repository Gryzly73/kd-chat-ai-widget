/**
 * Frontend logger that sends logs to backend
 */

let sessionId = null;
let backendUrl = null;

// Initialize logger with session ID and backend URL
export function initFrontendLogger(currentSessionId, currentBackendUrl = "http://localhost:8000") {
  sessionId = currentSessionId;
  backendUrl = currentBackendUrl;
}

// Send log to backend
async function sendLogToBackend(level, message, data = null) {
  if (!backendUrl) {
    // Fallback to default if not initialized
    backendUrl = "http://localhost:8000";
  }

  try {
    const logEntry = {
      level,
      message,
      data,
      timestamp: new Date().toISOString(),
      session_id: sessionId,
    };

    // backendUrl уже содержит /api/v1 (например, http://localhost:8000/api/v1)
    // поэтому просто добавляем путь к логам
    const logUrl = backendUrl.endsWith('/') 
      ? `${backendUrl}frontend-logs/`
      : `${backendUrl}/frontend-logs/`;
    
    await fetch(logUrl, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(logEntry),
    }).catch((err) => {
      // Silently fail - don't break the app if logging fails
      console.warn("[FrontendLogger] Failed to send log to backend:", err);
    });
  } catch (err) {
    // Silently fail
    console.warn("[FrontendLogger] Error sending log:", err);
  }
}

// Logger methods
export const frontendLogger = {
  debug: (message, data = null) => {
    console.debug(`[Frontend] ${message}`, data);
    sendLogToBackend("DEBUG", message, data);
  },
  info: (message, data = null) => {
    console.info(`[Frontend] ${message}`, data);
    sendLogToBackend("INFO", message, data);
  },
  warn: (message, data = null) => {
    console.warn(`[Frontend] ${message}`, data);
    sendLogToBackend("WARN", message, data);
  },
  error: (message, data = null) => {
    console.error(`[Frontend] ${message}`, data);
    sendLogToBackend("ERROR", message, data);
  },
};

export default frontendLogger;

