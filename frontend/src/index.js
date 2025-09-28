import React from "react";
import ReactDOM from "react-dom/client";
import { ThemeProvider } from "styled-components";
import { theme } from "./styles/theme";
import ChatWidget from "./components/ChatWidget";
import { generateSessionId, getCookie, getBackendUrl } from "./widget";
import config from "./config/config";
import "./index.css";

// Always get session ID from cookie or generate new one
const sessionId = getCookie("chat_ai_session_id") || generateSessionId();
const backendUrl = getBackendUrl();

// For development mode
if (config.isDevelopment) {
  const root = ReactDOM.createRoot(document.getElementById("root"));
  root.render(
    <ThemeProvider theme={theme}>
      <div style={{ padding: "20px" }}>
        <h1>Chat Widget Development</h1>
        <ChatWidget sessionId={sessionId} backendUrl={backendUrl} />
      </div>
    </ThemeProvider>
  );
}

// Export for standalone widget
export { default as ChatWidget } from "./components/ChatWidget";
export {
  initChatWidget,
  generateSessionId,
  getCookie,
  getBackendUrl,
} from "./widget";
