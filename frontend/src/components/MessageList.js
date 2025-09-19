import React from "react";
import styled, { keyframes } from "styled-components";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeSanitize from "rehype-sanitize";
import {
  messageBubbleBase,
  avatarBase,
  gradientBackground,
  respectReducedMotion,
  customScrollbar,
  codeBlock,
  inlineCode,
  linkStyles,
  focusStyles,
} from "../styles/mixins";
import TypingIndicator from "./TypingIndicator";
import UserAvatarIcon from "./UserAvatarIcon";
import BotAvatarIcon from "./BotAvatarIcon";
import ChatBackgroundIcon from "./ChatBackgroundIcon";

const fadeIn = keyframes`
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
`;

const typeWriter = keyframes`
  0% { opacity: 0; }
  50% { opacity: 1; }
  100% { opacity: 0; }
`;

const MessagesContainer = styled.div`
  flex: 1;
  overflow-y: auto;
  padding: ${(props) => props.theme.spacing.lg};
  background: ${(props) => props.theme.colors.backgroundLight};
  scroll-behavior: smooth;
  position: relative;
  ${customScrollbar}
`;

const BackgroundWrapper = styled.div`
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 0;
  pointer-events: none;
  overflow: hidden;
`;

const MessagesContent = styled.div`
  position: relative;
  z-index: 1;
  height: 100%;
`;

const MessageWrapper = styled.div`
  display: flex;
  margin-bottom: ${(props) => props.theme.spacing.md};

  ${(props) => props.$isUser && `justify-content: flex-end;`}

  /* animate only the last child to reduce layout thrashing */
  &:last-child {
    animation: ${fadeIn} ${(props) => props.theme.animations.durations.normal}
      ${(props) => props.theme.animations.easings.easeOut};
  }

  ${respectReducedMotion}
`;

const MessageBubble = styled.div`
  ${messageBubbleBase}
  transition: ${(props) => props.theme.transitions.fast};

  ${(props) =>
    props.$isUser
      ? `
        background: ${props.theme.colors.background};
        color: ${props.theme.colors.text};
        border: 1px solid ${props.theme.colors.brand.beige};
        border-bottom-right-radius: ${props.theme.borderRadius.xs};
        margin-left: auto; /* ensure user bubbles stay pinned to the right */
        box-shadow: ${props.theme.shadows.xs};
      `
      : `
        background: ${props.theme.colors.backgroundLight};
        color: ${props.theme.colors.text};
        border: 1px solid ${props.theme.colors.brand.beige};
        border-bottom-left-radius: ${props.theme.borderRadius.xs};
        box-shadow: ${props.theme.shadows.xs};
      `}

  ${(props) =>
    props.$isError &&
    `
        background: ${props.theme.colors.errorBg};
        color: ${props.theme.colors.errorText};
        border-color: ${props.theme.colors.errorBorder};
      `}

  ${(props) =>
    props.$isStreaming &&
    `
        position: relative;
        &:after {
          content: '|';
          display: inline-block;
          animation: ${typeWriter} ${props.theme.animations.durations.typing} infinite;
          font-weight: ${props.theme.fontWeights.bold};
          margin-left: 2px;
        }
      `}

  & pre {
    ${codeBlock}
  }

  & code {
    ${inlineCode}
  }

  & a {
    ${linkStyles}
  }

  & ul,
  & ol {
    margin: 0;
    padding-left: ${(props) => props.theme.spacing.xl};
  }
`;

const MessageTime = styled.div`
  font-size: ${(props) => props.theme.fontSizes.xs};
  opacity: 0.6;
  margin-top: ${(props) => props.theme.spacing.xs};
  text-align: ${(props) => (props.$isUser ? "right" : "left")};
`;

const Avatar = styled.div`
  ${avatarBase("md")}
  background: ${(props) => props.theme.colors.backgroundLight};
  border: 1px solid ${(props) => props.theme.colors.brand.beige};
  color: ${(props) => props.theme.colors.textMuted};

  ${(props) =>
    props.$isUser
      ? `
        margin-right: 0;
        margin-left: ${props.theme.spacing.sm};
      `
      : `
        margin-right: ${props.theme.spacing.sm};
      `}
`;

const EmptyState = styled.div`
  text-align: center;
  padding: ${(props) => props.theme.spacing.xxxxl}
    ${(props) => props.theme.spacing.xl};
  color: ${(props) => props.theme.colors.textSecondary};
`;

const WelcomeMessage = styled.div`
  ${gradientBackground("welcome")}
  border: 1px solid ${(props) => props.theme.colors.markdownBorder};
  border-radius: ${(props) => props.theme.borderRadius.md};
  padding: ${(props) => props.theme.spacing.lg};
  margin-bottom: ${(props) => props.theme.spacing.lg};
  color: ${(props) => props.theme.colors.markdownText};
  font-size: ${(props) => props.theme.fontSizes.md};
`;

const QuickReplies = styled.div`
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.sm};
  margin-top: ${(props) => props.theme.spacing.lg};
  align-items: flex-end;
`;

const QuickReply = styled.button`
  ${focusStyles}
  background: ${(props) => props.theme.colors.backgroundLight};
  border: 1px solid ${(props) => props.theme.colors.border};
  border-radius: ${(props) => props.theme.borderRadius.lg};
  padding: ${(props) => props.theme.spacing.xs}
    ${(props) => props.theme.spacing.md};
  font-size: ${(props) => props.theme.fontSizes.sm};
  color: ${(props) => props.theme.colors.textSecondary};
  cursor: pointer;
  transition: ${(props) => props.theme.transitions.button};

  &:hover {
    background: ${(props) => props.theme.colors.background};
    border-color: ${(props) => props.theme.colors.primary};
    color: ${(props) => props.theme.colors.text};
  }

  &:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
`;

// Move markdown plugin config outside component to avoid re-creation
const MARKDOWN_PLUGINS = {
  remarkPlugins: [remarkGfm],
  rehypePlugins: [rehypeSanitize],
};

// Provide a lightweight image renderer to enable lazy loading
const markdownComponents = {
  img: ({ node, ...props }) => (
    // eslint-disable-next-line jsx-a11y/alt-text
    <img
      {...props}
      loading="lazy"
      style={{ maxWidth: "100%", height: "auto" }}
      alt={props.alt || ""}
    />
  ),
};

// Grouping helper: group messages from same sender within 5 minutes
const shouldGroupWithPrevious = (prev, curr) => {
  if (!prev) return false;
  if (prev.type !== curr.type) return false;
  const prevTime = new Date(prev.timestamp).getTime();
  const currTime = new Date(curr.timestamp).getTime();
  if (Number.isNaN(prevTime) || Number.isNaN(currTime)) return false;
  return Math.abs(currTime - prevTime) < 5 * 60 * 1000; // 5 minutes
};

// Memoized MessageItem to reduce re-renders
const MessageItem = React.memo(
  function MessageItem({ message, showAvatar, showTime }) {
    return (
      <MessageWrapper $isUser={message.type === "user"}>
        {message.type !== "user" && showAvatar && (
          <Avatar $isUser={false} aria-hidden="true">
            <BotAvatarIcon />
          </Avatar>
        )}

        <div>
          <MessageBubble
            $isUser={message.type === "user"}
            $isError={message.type === "error"}
            $isStreaming={message.isStreaming}
          >
            <ReactMarkdown
              {...MARKDOWN_PLUGINS}
              components={markdownComponents}
            >
              {message.content}
            </ReactMarkdown>
          </MessageBubble>
          {showTime && (
            <MessageTime $isUser={message.type === "user"}>
              {formatTime(message.timestamp)}
            </MessageTime>
          )}
        </div>

        {message.type === "user" && showAvatar && (
          <Avatar $isUser={true} aria-hidden="true">
            <UserAvatarIcon />
          </Avatar>
        )}
      </MessageWrapper>
    );
  },
  (prevProps, nextProps) => {
    const a = prevProps.message;
    const b = nextProps.message;
    if (!a || !b) return a === b;
    if (a.id !== b.id) return false;
    if (a.content !== b.content) return false;
    if (a.isStreaming !== b.isStreaming) return false;
    if (a.type !== b.type) return false;
    if (prevProps.showAvatar !== nextProps.showAvatar) return false;
    if (prevProps.showTime !== nextProps.showTime) return false;
    return true;
  }
);

function formatTime(timestamp) {
  if (!timestamp) return "";
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return "";
  return date.toLocaleTimeString("ru-RU", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

const MessageList = ({
  messages,
  isTyping,
  messagesEndRef,
  onSendMessage,
}) => {
  const containerRef = React.useRef(null);
  const prevCount = React.useRef(messages.length);

  // Check if user is near bottom of container
  const isAtBottom = () => {
    const el = containerRef.current;
    if (!el) return true;
    return el.scrollHeight - el.scrollTop - el.clientHeight < 80; // threshold
  };

  // Auto-scroll only when new messages arrive and user was at bottom
  React.useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    if (messages.length > prevCount.current && isAtBottom()) {
      el.scrollTop = el.scrollHeight;
    }
    prevCount.current = messages.length;
  }, [messages]);

  // Memoize quick replies to prevent recreation on each render
  const quickReplies = React.useMemo(
    () => [
      "Помощь с выбором товара",
      "Какие способы оплаты?",
      "Расскажите о доставке",
    ],
    []
  );

  // Handle quick reply clicks
  const handleQuickReply = React.useCallback(
    (reply) => {
      if (onSendMessage) {
        onSendMessage(reply);
      }
    },
    [onSendMessage]
  );

  // Check if there are any user messages
  const hasUserMessages = React.useMemo(
    () => messages && messages.some((msg) => msg.type === "user"),
    [messages]
  );

  if (!messages || messages.length === 0) {
    const welcomeMessage = {
      id: "welcome",
      type: "assistant",
      content:
        "👋 Добро пожаловать!\nЯ ИИ помощник. Задайте вопрос — и я помогу!",
      timestamp: new Date().toISOString(),
    };

    return (
      <MessagesContainer ref={containerRef} role="log" aria-live="polite">
        <BackgroundWrapper>
          <ChatBackgroundIcon />
        </BackgroundWrapper>
        <MessagesContent>
          <MessageItem
            key={welcomeMessage.id}
            message={welcomeMessage}
            showAvatar={true}
            showTime={false}
          />
          <QuickReplies>
            {quickReplies.map((reply, index) => (
              <QuickReply key={index} onClick={() => handleQuickReply(reply)}>
                {reply}
              </QuickReply>
            ))}
          </QuickReplies>
          <div ref={messagesEndRef} />
        </MessagesContent>
      </MessagesContainer>
    );
  }

  // Build rendered list with grouping flags
  const rendered = [];
  for (let i = 0; i < messages.length; i++) {
    const msg = messages[i];
    const prev = messages[i - 1];
    const grouped = shouldGroupWithPrevious(prev, msg);
    rendered.push(
      <MessageItem
        key={msg.id}
        message={msg}
        showAvatar={!grouped}
        showTime={!grouped}
      />
    );
  }

  return (
    <MessagesContainer ref={containerRef} role="log" aria-live="polite">
      <BackgroundWrapper>
        <ChatBackgroundIcon />
      </BackgroundWrapper>
      <MessagesContent>
        {rendered}

        {isTyping && (
          <MessageWrapper>
            <Avatar $isUser={false} aria-hidden="true">
              <BotAvatarIcon />
            </Avatar>
            <div>
              <MessageBubble>
                <TypingIndicator />
              </MessageBubble>
            </div>
          </MessageWrapper>
        )}

        {!hasUserMessages && (
          <QuickReplies>
            {quickReplies.map((reply, index) => (
              <QuickReply key={index} onClick={() => handleQuickReply(reply)}>
                {reply}
              </QuickReply>
            ))}
          </QuickReplies>
        )}

        <div ref={messagesEndRef} />
      </MessagesContent>
    </MessagesContainer>
  );
};

export default MessageList;
