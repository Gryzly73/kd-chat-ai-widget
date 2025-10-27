import React, { useEffect, useCallback, useMemo } from "react";
import styled, { keyframes } from "styled-components";
import { useTheme } from "styled-components";
import {
  gradientBackground,
  focusStyles,
  cardShadow,
  responsiveContainer,
  respectReducedMotion,
  circularButton,
} from "../styles/mixins";
import MessageList from "./MessageList";
import MessageInput from "./MessageInput";
import SpeakerIcon from "./SpeakerIcon";

const slideIn = keyframes`
  from { transform: translateY(100%); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
`;

const ChatContainer = styled.div`
  position: absolute;
  bottom: ${(props) => props.theme.spacing.xs};
  right: ${(props) => props.theme.spacing.xs};
  width: ${(props) => props.theme.components.chat.width};
  height: ${(props) =>
    props.theme.components.chat.height}; /* Set initial height for desktop */
  ${cardShadow}
  ${responsiveContainer} /* Handles full-screen mode on mobile devices */
  display: flex;
  flex-direction: column;
  overflow: hidden;
  animation: ${slideIn} ${(props) => props.theme.animations.durations.slow}
    ${(props) => props.theme.animations.easings.cubicBezier};
  ${respectReducedMotion}

  /* Adaptive height for all screens above mobile - smooth scaling based on viewport */
  @media (min-width: ${(props) => props.theme.breakpoints.mobile}) {
    height: min(
      ${(props) => props.theme.components.chat.height},
      ${(props) => props.theme.components.chat.idealHeight}
    );
    max-height: ${(props) => props.theme.components.chat.maxHeight};
    min-height: ${(props) => props.theme.components.chat.minHeight};
  }
`;

const Header = styled.div`
  ${gradientBackground("primary")}
  color: ${(props) => props.theme.colors.textLight};
  padding: ${(props) => props.theme.spacing.lg}
    ${(props) => props.theme.spacing.xl};
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: ${(props) => props.theme.components.chat.headerHeight};
`;

const Title = styled.div`
  display: flex;
  flex-direction: column;
`;
const TitleText = styled.h3`
  margin: 0;
  font-size: ${(props) => props.theme.fontSizes.xxl};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
  display: flex;
  align-items: center;
  gap: ${(props) => props.theme.spacing.sm};
`;
const StatusDot = styled.div`
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background-color: ${(props) => props.color};
  flex-shrink: 0;
  transition: background-color ${(props) => props.theme.transitions.default};
`;
const StatusText = styled.span`
  font-size: ${(props) => props.theme.fontSizes.xs};
  opacity: 0.9;
  margin-top: 2px;
`;

const CloseButton = styled.button`
  ${circularButton}
  ${focusStyles}
  background: ${(props) => props.theme.colors.overlay};
  color: ${(props) => props.theme.colors.textLight};
  width: ${(props) => props.theme.components.button.sizes.sm.width};
  height: ${(props) => props.theme.components.button.sizes.sm.height};
  transition: ${(props) => props.theme.transitions.button};

  &:hover {
    background: ${(props) => props.theme.colors.overlayHover};
  }
`;

const ClearButton = styled.button`
  ${circularButton}
  ${focusStyles}
  background: ${(props) => props.theme.colors.overlay};
  color: ${(props) => props.theme.colors.textLight};
  width: ${(props) => props.theme.components.button.sizes.xs.width};
  height: ${(props) => props.theme.components.button.sizes.xs.height};
  font-size: ${(props) => props.theme.components.button.sizes.xs.fontSize};
  line-height: 1;
  transition: ${(props) => props.theme.transitions.button};

  &:hover {
    background: ${(props) => props.theme.colors.overlayHover};
  }
`;

const TTSButton = styled.button`
  ${circularButton}
  ${focusStyles}
  background: ${(props) => props.theme.colors.overlay};
  color: ${(props) => props.theme.colors.textLight};
  width: ${(props) => props.theme.components.button.sizes.xs.width};
  height: ${(props) => props.theme.components.button.sizes.xs.height};
  font-size: ${(props) => props.theme.components.button.sizes.xs.fontSize};
  line-height: 1;
  transition: ${(props) => props.theme.transitions.button};

  &:hover {
    background: ${(props) => props.theme.colors.overlayHover};
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const Content = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
`;

const ChatWindow = React.memo(
  ({
    messages,
    onSendMessage,
    onClose,
    onClearHistory,
    isTyping,
    connectionStatus,
    messagesEndRef,
    isOpen,
    ttsEnabled = false,
    onToggleTTS,
    onAnyButtonClick,
  }) => {
    // Note: MessageList now handles auto-scroll on open to ensure container-level control

    const theme = useTheme();

    // Memoize status text computation to prevent recalculation
    const statusText = useMemo(() => {
      switch (connectionStatus) {
        case "connected":
          return isTyping ? "ИИ печатает..." : "Онлайн";
        case "disconnected":
          return "Подключение...";
        case "error":
          return "Ошибка подключения";
        default:
          return "Подключение...";
      }
    }, [connectionStatus, isTyping]);

    // Memoize status color computation
    const statusColor = useMemo(() => {
      switch (connectionStatus) {
        case "connected":
          return "#2ed573"; // Keep for compatibility with inline styles
        case "disconnected":
          return "#ffa502";
        case "error":
          return "#ff4757";
        default:
          return "#ffa502";
      }
    }, [connectionStatus]);

    const rootRef = React.useRef(null);

    React.useEffect(() => {
      const root = rootRef.current;
      if (!root) return;
      const handler = (e) => {
        try {
          if (e.target && e.target.closest && e.target.closest("button")) {
            onAnyButtonClick && onAnyButtonClick();
          }
        } catch (err) {
          // ignore
        }
      };
      root.addEventListener("click", handler);
      return () => root.removeEventListener("click", handler);
    }, [onAnyButtonClick]);

    return (
      <ChatContainer ref={rootRef}>
        <Header>
          <Title>
            <TitleText>
              <StatusDot color={statusColor} />
              Онлайн-консультант
            </TitleText>
          </Title>
          <div style={{ display: "flex", gap: "8px", alignItems: "center" }}>
            {messages && messages.length > 0 && (
              <ClearButton
                onClick={() => onClearHistory && onClearHistory()}
                aria-label="Очистить историю"
                title="Очистить историю"
              >
                🗑
              </ClearButton>
            )}
            <TTSButton
              $isActive={ttsEnabled}
              onClick={() => onToggleTTS && onToggleTTS()}
              aria-label={
                ttsEnabled ? "Отключить озвучивание" : "Включить озвучивание"
              }
              title={
                ttsEnabled ? "Отключить озвучивание" : "Включить озвучивание"
              }
              disabled={!onToggleTTS}
            >
              <SpeakerIcon
                muted={!ttsEnabled}
                fillColor={theme.colors.textLight}
              />
            </TTSButton>
            <CloseButton
              onClick={onClose}
              aria-label="Закрыть чат"
              title="Закрыть чат"
            >
              ✕
            </CloseButton>
          </div>
        </Header>

        <Content>
          <MessageList
            messages={messages}
            isTyping={isTyping}
            messagesEndRef={messagesEndRef}
            onSendMessage={onSendMessage}
            isOpen={isOpen}
          />
          <MessageInput
            onSendMessage={onSendMessage}
            disabled={connectionStatus !== "connected"}
          />
        </Content>
      </ChatContainer>
    );
  },
  (prevProps, nextProps) => {
    // Custom comparison for better memoization
    return (
      prevProps.isOpen === nextProps.isOpen &&
      prevProps.isTyping === nextProps.isTyping &&
      prevProps.connectionStatus === nextProps.connectionStatus &&
      prevProps.messages.length === nextProps.messages.length &&
      prevProps.onSendMessage === nextProps.onSendMessage &&
      prevProps.onClose === nextProps.onClose &&
      prevProps.ttsEnabled === nextProps.ttsEnabled &&
      prevProps.onToggleTTS === nextProps.onToggleTTS &&
      prevProps.onAnyButtonClick === nextProps.onAnyButtonClick &&
      // Compare last message for streaming updates
      (prevProps.messages.length === 0 ||
        nextProps.messages.length === 0 ||
        prevProps.messages[prevProps.messages.length - 1]?.content ===
          nextProps.messages[nextProps.messages.length - 1]?.content)
    );
  }
);

ChatWindow.displayName = "ChatWindow";

export default ChatWindow;
