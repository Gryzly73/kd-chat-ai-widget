import React from "react";
import ReactDOM from "react-dom/client";
import { v4 as uuidv4 } from "uuid";
import { ThemeProvider } from "styled-components";
import { theme } from "./styles/theme";
import ChatWidget from "./components/ChatWidget";
import config, { getBackendUrl, getConfig } from "./config/config";

/** Save a cookie */
export function setCookie(name, value, days = null) {
  const expireDays = days || getConfig("widget.cookieExpireDays", 7);
  const expires = new Date(Date.now() + expireDays * 864e5).toUTCString();
  document.cookie = `${name}=${encodeURIComponent(
    value
  )}; expires=${expires}; path=/`;
}

/** Read a cookie */
export function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

/** Generate or get existing session ID */
export function generateSessionId() {
  const existingCookie = getCookie("chat_ai_session_id");
  if (existingCookie) return existingCookie;

  const sessionId = uuidv4();
  setCookie("chat_ai_session_id", sessionId, 7);
  return sessionId;
}

// Re-export getBackendUrl from config
export { getBackendUrl } from "./config/config";

/** Initialize the chat widget */
export function initChatWidget(containerId, sessionId = null, options = {}) {
  const defaultOptions = {
    backendUrl: getBackendUrl(),
    apiVersion: getConfig("api.version"),
    position: options.position || getConfig("widget.position") || "fixed",
    theme: getConfig("widget.theme"),
    language: getConfig("widget.language"),
    onError: (err) => console.error("Chat widget error:", err),
    autoRetry: getConfig("widget.autoRetry"),
    onMessage: null, // Callback for message events
    defaultOpen: null, // If null, use localStorage; if true/false, use that value
  };

  const config = { ...defaultOptions, ...options };
  const actualSessionId = sessionId || generateSessionId();

  const container = document.getElementById(containerId);
  if (!container) {
    console.error(`Chat widget container not found: ${containerId}`);
    return null;
  }

  try {
    const root = ReactDOM.createRoot(container);
    root.render(
      React.createElement(
        ThemeProvider,
        { theme },
        React.createElement(ChatWidget, {
          sessionId: actualSessionId,
          backendUrl: config.backendUrl,
          apiVersion: config.apiVersion,
          onError: config.onError,
          autoRetry: config.autoRetry,
          onMessage: config.onMessage,
          position: config.position,
          defaultOpen: config.defaultOpen,
          ...config,
        })
      )
    );

    console.log("Chat widget initialized", {
      containerId,
      sessionId: actualSessionId,
    });
    return {
      sessionId: actualSessionId,
      container,
      root,
      destroy: () => root.unmount(),
    };
  } catch (error) {
    console.error("Failed to initialize chat widget:", error);
    if (config.onError) config.onError(error);
    return null;
  }
}

// Export object for UMD build
const ChatAIWidget = {
  init: initChatWidget,
  initChatWidget: initChatWidget, // Alias for compatibility
  setCookie,
  getCookie,
  generateSessionId,
  getBackendUrl,
};

// Auto-initialize widgets on page load
if (typeof window !== "undefined") {
  window.ChatAIWidget = ChatAIWidget;

  // Auto-initialize widgets with data attributes
  document.addEventListener("DOMContentLoaded", () => {
    const widgets = document.querySelectorAll("[data-chat-widget]");
    widgets.forEach((widget) => {
      const backendUrl = widget.getAttribute("data-backend-url");
      const sessionId = widget.getAttribute("data-session-id");
      const containerId = widget.id || `chat-widget-${Date.now()}`;

      if (!widget.id) widget.id = containerId;

      initChatWidget(containerId, sessionId, { backendUrl });
    });
  });
}

export default ChatAIWidget;
