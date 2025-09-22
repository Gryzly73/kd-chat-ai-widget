import React from "react";
import ReactDOM from "react-dom/client";
import { v4 as uuidv4 } from "uuid";
import { ThemeProvider } from "styled-components";
import { theme } from "./styles/theme";
import ChatWidget from "./components/ChatWidget";

/** Save a cookie */
export function setCookie(name, value, days = 7) {
  const expires = new Date(Date.now() + days * 864e5).toUTCString();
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

/** Resolve backend URL based on protocol */
export function getBackendUrl() {
  return window.location.protocol === "https:"
    ? process.env.REACT_APP_BACKEND_URL_WSS
    : process.env.REACT_APP_BACKEND_URL_WS;
}

/** Initialize the chat widget */
export function initChatWidget(containerId, sessionId = null, options = {}) {
  const defaultOptions = {
    backendUrl: getBackendUrl(),
    apiVersion: "v1",
    position: "bottom-right",
    theme: "default",
    language: "ru",
    onError: (err) => console.error("Chat widget error:", err),
    autoRetry: true,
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
