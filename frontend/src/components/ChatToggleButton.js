import React, { useMemo } from "react";
import styled, { keyframes, css } from "styled-components";
import {
  circularButton,
  gradientBackground,
  focusStyles,
  respectReducedMotion,
  buttonSize,
  notificationBadge,
  statusIndicator,
  interactiveElement,
} from "../styles/mixins";
import MessageIcon from "./MessageIcon";

const pulse = keyframes`
  0% { transform: scale(1); }
  50% { transform: scale(1.05); }
  100% { transform: scale(1); }
`;

const bounce = keyframes`
  0%, 20%, 60%, 100% { transform: translateY(0); }
  40% { transform: translateY(-5px); }
  80% { transform: translateY(-2px); }
`;

const ButtonContainer = styled.button`
  ${buttonSize("lg")}
  ${circularButton}
  ${gradientBackground("primary")}
  ${interactiveElement}
  ${respectReducedMotion}
  
  bottom: ${(props) => props.theme.spacing.xs};
  right: ${(props) => props.theme.spacing.xs};
  box-shadow: ${(props) => props.theme.shadows.button};
  position: relative;
  overflow: hidden;

  &:hover {
    transform: translateY(-2px);
    box-shadow: ${(props) => props.theme.shadows.buttonHover};
  }

  &:active {
    transform: translateY(0);
  }

  ${(props) =>
    props.$hasNewMessages &&
    css`
      animation: ${pulse} ${props.theme.animations.durations.pulse} infinite;
    `}

  ${(props) =>
    props.$connectionStatus === "error" &&
    css`
      ${gradientBackground("error")}
      animation: ${bounce} ${props.theme.animations.durations.bounce} ${props
        .theme.animations.easings.easeInOut};
    `}

  ${(props) =>
    props.$connectionStatus === "disconnected" &&
    css`
      ${gradientBackground("disabled")}
    `}

  /* When chat is open — smoothly hiding the button */
  ${(props) =>
    props.$isOpen &&
    css`
      opacity: 0;
      transform: translateY(${props.theme.spacing.md}) scale(0.85);
      box-shadow: ${props.theme.shadows.none};
      pointer-events: none;
    `}
`;

const IconWrapper = styled.div`
  color: ${(props) => props.theme.colors.textLight};
  width: calc(${(props) => props.theme.spacing.xxxl} * 1.5);
  height: calc(${(props) => props.theme.spacing.xxxl} * 1.5);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: ${(props) => props.theme.transitions.transform};
  opacity: 1;

  ${(props) =>
    props.$isOpen &&
    css`
      opacity: 0;
      transform: scale(0.7) rotate(20deg);
      pointer-events: none;
    `}
`;

const NotificationDot = styled.div`
  ${notificationBadge}
  animation: ${pulse} ${(props) =>
    props.theme.animations.durations.pulse} infinite;
  ${respectReducedMotion}
`;

const StatusIndicator = styled.div`
  ${statusIndicator}
  bottom: 2px;
  right: 2px;
  opacity: 1;
  transform: scale(1);

  ${(props) => {
    switch (props.$status) {
      case "connected":
        return `background: ${props.theme.colors.success};`;
      case "disconnected":
        return `background: ${props.theme.colors.textSecondary};`;
      case "error":
        return `background: ${props.theme.colors.error};`;
      default:
        return `background: ${props.theme.colors.warning};`;
    }
  }}

  ${(props) =>
    props.$isOpen &&
    css`
      opacity: 0;
      transform: scale(0.6);
      pointer-events: none;
    `}
`;

const ChatToggleButton = React.memo(
  ({ onClick, isOpen, hasNewMessages, connectionStatus }) => {
    // Memoize title computation to prevent recalculation on each render
    const title = useMemo(() => {
      switch (connectionStatus) {
        case "connected":
          return isOpen ? "Закрыть чат" : "Открыть чат";
        case "disconnected":
          return "Подключение...";
        case "error":
          return "Ошибка подключения";
        default:
          return "Чат";
      }
    }, [connectionStatus, isOpen]);

    return (
      <ButtonContainer
        onClick={onClick}
        $isOpen={isOpen}
        $hasNewMessages={hasNewMessages}
        $connectionStatus={connectionStatus}
        title={title}
        aria-label={title}
        aria-hidden={isOpen}
        tabIndex={isOpen ? -1 : 0}
      >
        <IconWrapper $isOpen={isOpen} aria-hidden={isOpen}>
          <MessageIcon
            fillColor={isOpen ? undefined : undefined}
            strokeColor={isOpen ? undefined : undefined}
          />
        </IconWrapper>
        {hasNewMessages && !isOpen && <NotificationDot />}
        <StatusIndicator $status={connectionStatus} $isOpen={isOpen} />
      </ButtonContainer>
    );
  },
  (prevProps, nextProps) => {
    // Custom comparison function for better memoization
    return (
      prevProps.isOpen === nextProps.isOpen &&
      prevProps.hasNewMessages === nextProps.hasNewMessages &&
      prevProps.connectionStatus === nextProps.connectionStatus &&
      prevProps.onClick === nextProps.onClick
    );
  }
);

ChatToggleButton.displayName = "ChatToggleButton";

export default ChatToggleButton;
