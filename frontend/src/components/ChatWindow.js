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
  avatarBase,
} from "../styles/mixins";
import MessageList from "./MessageList";
import MessageInput from "./MessageInput";
import SpeakerIcon from "./SpeakerIcon";
import BotAvatarIcon from "./BotAvatarIcon";
import botAvatarImage from "../assets/ai_avatar/kd_ai_avatar_main.png";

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

const HeaderTitle = styled.div`
  display: flex;
  align-items: center;
  gap: ${(props) => props.theme.spacing.lg};
`;

const HeaderAvatarButton = styled.button`
  ${avatarBase("lg")}
  overflow: hidden;
  border: 2px solid ${(props) => props.theme.colors.overlay};
  background: ${(props) => props.theme.colors.backgroundLight};
  box-shadow: ${(props) => props.theme.shadows.xs};
  cursor: pointer;
  padding: 0;
  border-radius: ${(props) => props.theme.borderRadius.round};
  transition: ${(props) => props.theme.transitions.button};
  border: none;

  &:hover {
    box-shadow: ${(props) => props.theme.shadows.md};
    transform: scale(1.05);
  }

  &:focus-visible {
    outline: 2px solid ${(props) => props.theme.colors.textLight};
    outline-offset: 2px;
  }
`;
const TitleText = styled.h3`
  margin: 0;
  font-size: ${(props) => props.theme.fontSizes.xxl};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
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

const AvatarModalOverlay = styled.div`
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: ${(props) => props.theme.zIndex.modal};
`;

const AvatarModalContent = styled.div`
  background: ${(props) => props.theme.colors.backgroundLight};
  padding: ${(props) => props.theme.spacing.lg};
  border-radius: ${(props) => props.theme.borderRadius.lg};
  box-shadow: ${(props) => props.theme.shadows.xl};
  max-width: 90vw;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.md};
  position: relative;
`;

const AvatarModalImage = styled.img`
  max-width: 70vw;
  max-height: 70vh;
  width: auto;
  height: auto;
  border-radius: ${(props) => props.theme.borderRadius.md};
  object-fit: contain;
`;

const AvatarModalClose = styled.button`
  position: absolute;
  top: ${(props) => props.theme.spacing.sm};
  right: ${(props) => props.theme.spacing.sm};
  ${circularButton}
  ${focusStyles}
  background: ${(props) => props.theme.colors.background};
  color: ${(props) => props.theme.colors.text};
  width: ${(props) => props.theme.components.button.sizes.sm.width};
  height: ${(props) => props.theme.components.button.sizes.sm.height};
  font-size: ${(props) => props.theme.components.button.sizes.sm.fontSize};
`;

const ChatWindow = React.memo(
  ({
    messages,
    onSendMessage,
    onLocalMessage,
    sessionId,
    onClose,
    onClearHistory,
    isTyping,
    connectionStatus,
    messagesEndRef,
    isOpen,
    ttsEnabled = false,
    onToggleTTS,
    onAnyButtonClick,
    onStartTyping,
  }) => {
    // Note: MessageList now handles auto-scroll on open to ensure container-level control

    const theme = useTheme();
    const [isAvatarModalOpen, setIsAvatarModalOpen] = React.useState(false);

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

    const handleAvatarOpen = React.useCallback(() => {
      setIsAvatarModalOpen(true);
    }, []);

    const handleAvatarClose = React.useCallback(() => {
      setIsAvatarModalOpen(false);
    }, []);

    React.useEffect(() => {
      if (!isAvatarModalOpen) return undefined;
      const handleKeyDown = (event) => {
        if (event.key === "Escape") {
          setIsAvatarModalOpen(false);
        }
      };
      window.addEventListener("keydown", handleKeyDown);
      return () => window.removeEventListener("keydown", handleKeyDown);
    }, [isAvatarModalOpen]);

    return (
      <ChatContainer ref={rootRef}>
        <Header>
          <HeaderTitle>
            <HeaderAvatarButton
              type="button"
              onClick={handleAvatarOpen}
              aria-label="Показать увеличенный аватар"
            >
              <BotAvatarIcon />
            </HeaderAvatarButton>
            <Title>
              <TitleText>Онлайн-консультант</TitleText>
              <StatusText>{statusText}</StatusText>
            </Title>
          </HeaderTitle>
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
            onLocalMessage={onLocalMessage}
            disabled={connectionStatus !== "connected"}
            sessionId={sessionId}
            onStartTyping={onStartTyping}
          />
        </Content>
        {isAvatarModalOpen && (
          <AvatarModalOverlay
            onClick={handleAvatarClose}
            role="dialog"
            aria-modal="true"
            aria-label="Изображение аватара консультанта"
          >
            <AvatarModalContent onClick={(event) => event.stopPropagation()}>
              <AvatarModalClose
                type="button"
                onClick={handleAvatarClose}
                aria-label="Закрыть изображение аватара"
              >
                ✕
              </AvatarModalClose>
              <AvatarModalImage
                src={botAvatarImage}
                alt="Увеличенный аватар консультанта"
              />
            </AvatarModalContent>
          </AvatarModalOverlay>
        )}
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
