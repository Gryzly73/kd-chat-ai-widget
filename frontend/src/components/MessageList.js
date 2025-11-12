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
import SearchButton from "./SearchButton";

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
  overflow-x: hidden; /* prevent horizontal scroll of parent when children scroll internally */
  padding: ${(props) => props.theme.spacing.lg};
  margin-bottom: ${(props) => props.theme.spacing.lg};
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
  display: grid;
  margin-bottom: ${(props) => props.theme.spacing.md};
  align-items: start;
  column-gap: ${(props) => props.theme.spacing.sm};

  /* For user messages layout: [spacer][bubble][avatar]; for assistant: [avatar][bubble][spacer] */
  grid-template-columns: ${(props) =>
    props.$isUser
      ? `1fr auto ${props.theme.components.avatar.sizes.md.width}`
      : `${props.theme.components.avatar.sizes.md.width} auto 1fr`};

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
  /* Allow bubble to shrink to content width; limit maximum width to avoid overflow */
  display: inline-block;
  width: auto;
  max-width: calc(
    100% -
      (
        ${(props) => props.theme.components.avatar.sizes.md.width} +
          ${(props) => props.theme.spacing.sm}
      )
  );

  ${(props) =>
    props.$isUser
      ? `
        background: ${props.theme.colors.background};
        color: ${props.theme.colors.text};
        border: 1px solid ${props.theme.colors.brand.beige};
        border-bottom-right-radius: ${props.theme.borderRadius.xs};
        /* pinned to the right via parent flex alignment */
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

const MessageContentWrapper = styled.div`
  min-width: 0;
  ${(props) =>
    props.$isUser
      ? `
        display: flex;
        flex-direction: column; /* stack bubble and time vertically */
        align-items: flex-end; /* align user items to the right */
        flex: 0 0 auto; /* don't grow, shrink to content */
      `
      : `
        display: flex;
        flex-direction: column; /* stack bubble and time vertically */
        align-items: flex-start; /* align assistant items to the left */
        flex: 1 1 auto; /* assistant messages fill remaining space */
      `}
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
        margin-left: 0; /* rely on MessageWrapper column-gap for spacing */
      `
      : `
        margin-right: 0; /* rely on MessageWrapper column-gap for spacing */
      `}

  ${(props) =>
    props.$hidden &&
    `
      visibility: hidden; /* keep layout space while hiding avatar */
      opacity: 0;
      pointer-events: none;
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

// Styles for product cards and navigation
const ProductCardsRow = styled.div`
  display: flex;
  gap: ${(props) => props.theme.spacing.sm};
  width: 100%;
  max-width: 100%;
  min-width: 0; /* allow flex children to shrink without overflowing parent */
  box-sizing: border-box;
  overflow-x: auto;
  padding: ${(props) => props.theme.spacing.sm} 0;
  -webkit-overflow-scrolling: touch;
  scrollbar-width: thin;
  /* Ensure horizontal scroll only within this row and not affecting parent */
  scroll-snap-type: x proximity;
  padding-bottom: 4px; /* small spacing so scrollbar doesn't overlap content */
  /* Prevent parent vertical scroll from hijacking horizontal swipe on touch */
  touch-action: pan-x;
  overscroll-behavior-x: contain;
`;

const ProductCard = styled.div`
  min-width: 140px;
  max-width: 170px;
  background: ${(props) => props.theme.colors.background};
  border: 1px solid ${(props) => props.theme.colors.border};
  border-radius: ${(props) => props.theme.borderRadius.md};
  overflow: hidden;
  display: flex;
  flex: 0 0 auto;
  flex-direction: column;
  scroll-snap-align: start;
`;

const ProductImageWrapper = styled.div`
  width: 100%;
  height: 90px; /* reduced height to make card smaller */
  display: flex;
  align-items: center;
  justify-content: center;
  background: ${(props) => props.theme.colors.backgroundLight};
  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
`;

const PlaceholderImage = styled.div`
  width: 48px;
  height: 48px;
  background: ${(props) => props.theme.colors.border};
  border-radius: ${(props) => props.theme.borderRadius.sm};
`;

const ProductInfo = styled.div`
  padding: ${(props) => props.theme.spacing.sm};
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.xs};
`;

const ProductTitle = styled.div`
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.text};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`;

const ProductPrice = styled.div`
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.textSecondary};
`;

const ProductScores = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: ${(props) => props.theme.spacing.xs};
  padding-top: ${(props) => props.theme.spacing.xs};
  border-top: 1px solid ${(props) => props.theme.colors.border};
`;

const ScoreItem = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: ${(props) => props.theme.fontSizes.xs};
`;

const ScoreLabel = styled.span`
  color: ${(props) => props.theme.colors.textSecondary};
  font-weight: ${(props) => props.theme.fontWeights.normal};
`;

const ScoreValue = styled.span`
  color: ${(props) => props.theme.colors.primary};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
`;

const ProductActions = styled.div`
  margin-top: auto;
  display: flex;
  justify-content: flex-end;
`;

const ViewButton = styled.button`
  ${focusStyles}
  background: ${(props) => props.theme.colors.primary};
  color: #fff;
  border: none;
  border-radius: ${(props) => props.theme.borderRadius.sm};
  padding: ${(props) => props.theme.spacing.xs}
    ${(props) => props.theme.spacing.sm};
  cursor: pointer;
  font-size: ${(props) => props.theme.fontSizes.xs};
`;

const NavigationLinks = styled.div`
  display: flex;
  gap: ${(props) => props.theme.spacing.xs};
  margin-top: ${(props) => props.theme.spacing.sm};
  flex-wrap: wrap;
`;

const NavLinkButton = styled.button`
  ${focusStyles}
  background: ${(props) => props.theme.colors.backgroundLight};
  border: 1px solid ${(props) => props.theme.colors.border};
  color: ${(props) => props.theme.colors.primary};
  padding: ${(props) => props.theme.spacing.xs}
    ${(props) => props.theme.spacing.sm};
  border-radius: ${(props) => props.theme.borderRadius.lg};
  cursor: pointer;
  font-size: ${(props) => props.theme.fontSizes.xs};
`;

const NavItem = styled.div`
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: ${(props) => props.theme.spacing.xs};
  margin-top: ${(props) => props.theme.spacing.sm};
`;

const NavName = styled.div`
  font-size: ${(props) => props.theme.fontSizes.sm};
  color: ${(props) => props.theme.colors.text};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
`;

const ButtonsRow = styled.div`
  display: flex;
  justify-content: flex-end;
  gap: ${(props) => props.theme.spacing.sm};
  padding: ${(props) => props.theme.spacing.sm} 0;
  margin-top: ${(props) => props.theme.spacing.sm};
  flex-wrap: wrap;
`;

const ExtractedFieldsContainer = styled.div`
  margin-top: ${(props) => props.theme.spacing.md};
  padding: ${(props) => props.theme.spacing.md};
  background: ${(props) => props.theme.colors.backgroundLight};
  border: 1px solid ${(props) => props.theme.colors.border};
  border-radius: ${(props) => props.theme.borderRadius.md};
`;

const ExtractedFieldsTitle = styled.div`
  font-size: ${(props) => props.theme.fontSizes.sm};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
  color: ${(props) => props.theme.colors.text};
  margin-bottom: ${(props) => props.theme.spacing.sm};
`;

const ExtractedFieldsList = styled.ul`
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.xs};
`;

const ExtractedFieldItem = styled.li`
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.textSecondary};
  display: flex;
  gap: ${(props) => props.theme.spacing.xs};
  
  &::before {
    content: "•";
    color: ${(props) => props.theme.colors.primary};
  }
`;

const NavActionButton = styled.button`
  ${focusStyles}
  background: ${(props) => props.theme.colors.primary};
  color: #fff;
  border: none;
  border-radius: ${(props) => props.theme.borderRadius.sm};
  padding: ${(props) => props.theme.spacing.xs}
    ${(props) => props.theme.spacing.sm};
  cursor: pointer;
  font-size: ${(props) => props.theme.fontSizes.xs};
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
  function MessageItem({ message, showAvatar, showTime, onSendMessage, onStartSearch }) {
    // DEBUG: Log all assistant messages
    React.useEffect(() => {
      if (message.type === "assistant") {
        console.log("[MessageItem] Rendering assistant message", {
          id: message.id,
          content: message.content?.substring(0, 50),
          has_content: !!message.content,
          has_product_cards: !!message.product_cards,
          product_cards_count: message.product_cards?.length || 0,
          showAvatar: showAvatar,
        });
      }
      if (message.type === "dialog_extraction_response") {
        // Import here to avoid circular dependencies
        import("../utils/frontendLogger").then(({ frontendLogger }) => {
          frontendLogger.debug("Rendering dialog_extraction_response", {
            id: message.id,
            content: message.content,
            content_length: message.content?.length,
            has_content: !!message.content,
            message_metadata: message.message_metadata,
            full_message: message,
          });
        });
      }
    }, [message.id, message.type, message.content]);
    
    // normalize navigation items to support both legacy map and new {name,url} object
    const navigationItems = React.useMemo(() => {
      const nav = message.navigation_info;
      if (!nav) return null;
      if (Array.isArray(nav)) return nav;
      if (typeof nav === "object") {
        // new format: { name, url }
        if (nav.name || nav.url) return [nav];
        // legacy format: { key: value }
        return Object.entries(nav).map(([k, v]) => ({ key: k, value: v }));
      }
      return null;
    }, [message.navigation_info]);
    const wrapperRef = React.useRef(null);
    const contentRef = React.useRef(null);

    React.useEffect(() => {
      // Diagnostic logging in development to inspect layout issues
      if (process.env.NODE_ENV !== "production") {
        try {
          const w = wrapperRef.current;
          const c = contentRef.current;
          if (w && c) {
            const wr = w.getBoundingClientRect();
            const cr = c.getBoundingClientRect();
            console.debug("[MessageItem layout] id=", message.id, {
              isUser: message.type === "user",
              showAvatar,
              wrapperWidth: Math.round(wr.width),
              contentWidth: Math.round(cr.width),
              contentLeft: Math.round(cr.left - wr.left),
            });
          }
        } catch (err) {
          // ignore
        }
      }
    }, [message.id, message.type, showAvatar, message.content]);

    return (
      <MessageWrapper ref={wrapperRef} $isUser={message.type === "user"}>
        {/* left slot: bot avatar for assistant, invisible spacer for user */}
        <Avatar
          $isUser={false}
          $hidden={message.type === "user" ? true : !showAvatar}
          aria-hidden="true"
        >
          {message.type !== "user" && showAvatar && <BotAvatarIcon />}
        </Avatar>

        <MessageContentWrapper
          ref={contentRef}
          $isUser={message.type === "user"}
        >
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

          {/* Render message time under the bubble */}
          {showTime && (
            <MessageTime $isUser={message.type === "user"}>
              {formatTime(message.timestamp)}
            </MessageTime>
          )}

          {/* Render product cards if present - ограничиваем до 4 товаров */}
          {message.product_cards && Array.isArray(message.product_cards) && (
            <ProductCardsRow role="list">
              {message.product_cards.slice(0, 4).map((card) => (
                <ProductCard key={card.id} role="listitem">
                  <ProductImageWrapper>
                    {card.image_url ? (
                      // eslint-disable-next-line jsx-a11y/alt-text
                      <img
                        src={card.image_url}
                        loading="lazy"
                        alt={card.name || ""}
                      />
                    ) : (
                      <PlaceholderImage />
                    )}
                  </ProductImageWrapper>
                  <ProductInfo>
                    <ProductTitle>{card.name}</ProductTitle>
                    {typeof card.price !== "undefined" && (
                      <ProductPrice>
                        {card.price} {card.currency || "RUB"}
                      </ProductPrice>
                    )}
                    {/* Отображаем scores если они есть */}
                    {((card.vector_score !== undefined && card.vector_score !== null && typeof card.vector_score === 'number') ||
                      (card.bm25_score !== undefined && card.bm25_score !== null && typeof card.bm25_score === 'number')) && (
                      <ProductScores>
                        {card.vector_score !== undefined && card.vector_score !== null && typeof card.vector_score === 'number' && (
                          <ScoreItem>
                            <ScoreLabel>Vector:</ScoreLabel>
                            <ScoreValue>{card.vector_score.toFixed(3)}</ScoreValue>
                          </ScoreItem>
                        )}
                        {card.bm25_score !== undefined && card.bm25_score !== null && typeof card.bm25_score === 'number' && (
                          <ScoreItem>
                            <ScoreLabel>BM25:</ScoreLabel>
                            <ScoreValue>{card.bm25_score.toFixed(3)}</ScoreValue>
                          </ScoreItem>
                        )}
                      </ProductScores>
                    )}
                    <ProductActions>
                      <ViewButton
                        onClick={() => {
                          if (card.product_url)
                            window.open(card.product_url, "_self");
                        }}
                        disabled={!card.product_url}
                      >
                        Посмотреть
                      </ViewButton>
                    </ProductActions>
                  </ProductInfo>
                </ProductCard>
              ))}
            </ProductCardsRow>
          )}

          {/* Render navigation info if present */}
          {navigationItems && (
            <NavigationLinks>
              {navigationItems.map((item, idx) => {
                // item may be { name, url } or { key, value }
                if (item.url || item.name) {
                  const name = item.name || item.url;
                  const url = item.url;
                  return (
                    <NavItem key={item.url || item.name || idx}>
                      <NavName>{name}</NavName>
                      <NavActionButton
                        onClick={() => {
                          if (url) window.open(url, "_self");
                          else if (onSendMessage)
                            onSendMessage(`/go ${item.name || name}`);
                        }}
                        disabled={!url && !onSendMessage}
                      >
                        Перейти
                      </NavActionButton>
                    </NavItem>
                  );
                }
                // legacy key:value pair
                return (
                  <NavLinkButton
                    key={item.key || idx}
                    onClick={() => {
                      if (onSendMessage)
                        onSendMessage(`/go ${item.key}:${item.value}`);
                    }}
                  >
                    {item.value}
                  </NavLinkButton>
                );
              })}
            </NavigationLinks>
          )}

          {/* Render extracted fields and search button for dialog_extraction_response */}
          {message.type === "dialog_extraction_response" && (
            <>
              {/* Убрали дублирующий блок "Найденные характеристики" - информация уже в основном сообщении */}
              {/* DEBUG: Log button rendering conditions */}
              {(() => {
                const shouldShow = message.message_metadata?.show_search_button;
                const hasCallback = !!onStartSearch;
                if (message.type === "dialog_extraction_response") {
                  import("../utils/frontendLogger").then(({ frontendLogger }) => {
                    frontendLogger.debug("Checking search button visibility", {
                      message_id: message.id,
                      show_search_button: shouldShow,
                      has_onStartSearch: hasCallback,
                      message_metadata: message.message_metadata,
                      will_render: shouldShow && hasCallback,
                    });
                  });
                }
                return null;
              })()}
              {/* Render buttons: search and clear context */}
              {message.message_metadata?.show_search_button && (
                <ButtonsRow>
                  {onStartSearch && (
                    <SearchButton 
                      onClick={() => onStartSearch()} 
                      small={true}
                      containerProps={{ padding: "0", marginTop: "0" }}
                    >
                      Начать поиск
                    </SearchButton>
                  )}
                  {onSendMessage && (
                    <SearchButton 
                      onClick={() => {
                        if (onSendMessage) {
                          onSendMessage("/clear_context");
                        }
                      }}
                      variant="secondary"
                      small={true}
                      containerProps={{ padding: "0", marginTop: "0" }}
                    >
                      Очистить
                    </SearchButton>
                  )}
                </ButtonsRow>
              )}
            </>
          )}

          {/* Render clear context button for confirm_clear_context messages */}
          {message.type === "confirm_clear_context" && (
            <ButtonsRow>
              <SearchButton 
                onClick={() => {
                  if (onSendMessage) {
                    onSendMessage("/clear_context");
                  }
                }}
                small={true}
                containerProps={{ padding: "0", marginTop: "0" }}
              >
                Очистить и начать новый поиск
              </SearchButton>
            </ButtonsRow>
          )}

          {/* time now rendered inside bubble */}
        </MessageContentWrapper>

        {/* right slot: user avatar for user messages, invisible spacer for assistant */}
        <Avatar
          $isUser={true}
          $hidden={message.type !== "user" ? true : !showAvatar}
          aria-hidden="true"
        >
          {message.type === "user" && showAvatar && <UserAvatarIcon />}
        </Avatar>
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
  messagesContainerRef,
  isOpen,
  onStartSearch,
}) => {
  const containerRef = messagesContainerRef || React.useRef(null);
  const prevCount = React.useRef(messages.length);

  // Pagination for lazy-loading older messages on scroll up
  const PAGE_SIZE = 10;
  const [visibleStart, setVisibleStart] = React.useState(() =>
    Math.max(0, (messages && messages.length) - PAGE_SIZE)
  );

  // When chat is opened, ensure we show the latest messages and scroll to bottom.
  // Use a ref to avoid racing with the DOM updates caused by changing visibleStart
  const scrollOnOpenRef = React.useRef(false);
  React.useEffect(() => {
    if (!isOpen) return;
    const el = containerRef.current;
    if (!el) return;
    // ensure last page is visible and mark that we should scroll after DOM updates
    const targetStart = Math.max(0, (messages && messages.length) - PAGE_SIZE);
    setVisibleStart(targetStart);
    scrollOnOpenRef.current = true;
    // If visibleStart already equals target, perform scroll immediately
    if (targetStart === visibleStart) {
      requestAnimationFrame(() => {
        el.scrollTop = el.scrollHeight;
        scrollOnOpenRef.current = false;
      });
    }
  }, [isOpen, messages.length]);

  // After visibleStart (and DOM) updates, perform the actual scroll if requested
  React.useEffect(() => {
    if (!scrollOnOpenRef.current) return;
    const el = containerRef.current;
    if (!el) return;
    // wait for browser to paint updated DOM, then jump to bottom
    requestAnimationFrame(() => {
      el.scrollTop = el.scrollHeight;
      // also perform several attempts in case further lazy loading changes height
      tryScrollToBottom();
      scrollOnOpenRef.current = false;
    });
  }, [visibleStart]);

  // Check if user is near bottom of container
  const isAtBottom = () => {
    const el = containerRef.current;
    if (!el) return true;
    return el.scrollHeight - el.scrollTop - el.clientHeight < 80; // threshold
  };

  // Try to robustly scroll to bottom several times to avoid races with lazy loading
  const tryScrollToBottom = (maxAttempts = 5) => {
    const el = containerRef.current;
    if (!el) return;
    const delays = [0, 50, 100, 200, 400];
    const attempts = Math.min(maxAttempts, delays.length);
    for (let i = 0; i < attempts; i++) {
      setTimeout(() => {
        const e = containerRef.current;
        if (!e) return;
        e.scrollTop = e.scrollHeight;
        // debug log to observe timing/values during open
        // English one-line comment as required by project rules
        console.debug(
          `[MessageList] tryScrollToBottom attempt ${
            i + 1
          } / ${attempts}: scrollTop=${e.scrollTop}, scrollHeight=${
            e.scrollHeight
          }`
        );
      }, delays[i]);
    }
  };

  // Handle scroll: if user scrolls near top and there are older messages, load more
  const handleScroll = React.useCallback(() => {
    const el = containerRef.current;
    if (!el) return;
    if (el.scrollTop < 80 && visibleStart > 0) {
      const prevScrollHeight = el.scrollHeight;
      setVisibleStart((prev) => Math.max(0, prev - PAGE_SIZE));
      // adjust scroll position after DOM updates to keep view stable
      requestAnimationFrame(() => {
        const newScrollHeight = el.scrollHeight;
        el.scrollTop = newScrollHeight - prevScrollHeight + el.scrollTop;
      });
    }
  }, [visibleStart]);

  // Auto-scroll only when new messages arrive and user was at bottom
  React.useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    if (messages.length > prevCount.current && isAtBottom()) {
      // new incoming message: show last PAGE_SIZE messages unless user had already paged
      setVisibleStart(Math.max(0, messages.length - PAGE_SIZE));
      el.scrollTop = el.scrollHeight;
    }
    // If messages were removed (e.g. cleared), reset visibleStart
    if (messages.length === 0) setVisibleStart(0);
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
      <MessagesContainer
        ref={containerRef}
        role="log"
        aria-live="polite"
        onScroll={handleScroll}
      >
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
  // Determine which slice of messages to render (last N by default)
  const displayedMessages = messages.slice(visibleStart);
  console.log("[MessageList] Rendering messages", {
    total_messages: messages.length,
    visible_start: visibleStart,
    displayed_count: displayedMessages.length,
    displayed_types: displayedMessages.map(m => ({ type: m.type, id: m.id, has_content: !!m.content })),
  });
  const rendered = [];
  for (let i = 0; i < displayedMessages.length; i++) {
    const msg = displayedMessages[i];
    const prev = displayedMessages[i - 1];
    // If this is the first rendered item but we sliced the array, compare with the
    // real previous message in the full array to preserve grouping behavior
    const realPrev = i === 0 ? messages[visibleStart - 1] : prev;
    const grouped = shouldGroupWithPrevious(realPrev, msg);
    console.log("[MessageList] Rendering message item", {
      index: i,
      id: msg.id,
      type: msg.type,
      has_content: !!msg.content,
      content_preview: msg.content?.substring(0, 50),
      has_product_cards: !!msg.product_cards,
      product_cards_count: msg.product_cards?.length || 0,
      grouped: grouped,
    });
    rendered.push(
      <MessageItem
        key={msg.id}
        message={msg}
        showAvatar={!grouped}
        showTime={!grouped}
        onSendMessage={onSendMessage}
        onStartSearch={onStartSearch}
      />
    );
  }

  return (
    <MessagesContainer
      ref={containerRef}
      role="log"
      aria-live="polite"
      onScroll={handleScroll}
    >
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
