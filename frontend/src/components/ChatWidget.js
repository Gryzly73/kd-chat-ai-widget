import React, {
  useState,
  useEffect,
  useRef,
  useCallback,
  useMemo,
} from "react";
import styled from "styled-components";
import { v4 as uuidv4 } from "uuid";
import ChatToggleButton from "./ChatToggleButton";
import ChatWindow from "./ChatWindow";
import { useWebSocket } from "../hooks/useWebSocket";
import { useErrorHandler } from "../hooks/useErrorHandler";
import { useUserActivityTracking } from "../hooks/useEventListeners";
import { initFrontendLogger, frontendLogger } from "../utils/frontendLogger";

const WidgetContainer = styled.div`
  position: ${(props) => props.position || "fixed"};
  ${(props) => {
    if (props.position === "fixed") {
      return `
        bottom: ${props.theme.spacing.xl};
        right: ${props.theme.spacing.xl};
      `;
    } else if (props.position === "relative" || props.position === "absolute") {
      return `
        width: 100%;
        height: 100%;
        max-height: 100%;
        display: flex;
        flex-direction: column;
      `;
    }
    return "";
  }}
  z-index: ${(props) => props.theme.zIndex.widget};
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto",
    sans-serif;
`;

const StatusIndicator = styled.div`
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.textSecondary};
  margin-bottom: ${(props) => props.theme.spacing.xs};
`;

const ChatWidget = ({
  sessionId: providedSessionId,
  backendUrl,
  apiVersion = "v1",
  onError,
  autoRetry = true,
  onMessage = null, // Callback for message events
  position = "fixed", // Position: "fixed", "relative", or "absolute"
  defaultOpen = null, // If null, use localStorage; if true/false, use that value
}) => {
  const OPEN_STATE_KEY = `chat_widget_open_${providedSessionId || "default"}`;

  const [isOpen, setIsOpen] = useState(() => {
    // If defaultOpen is explicitly set, use it
    if (defaultOpen !== null) {
      return defaultOpen;
    }
    // Otherwise, use localStorage
    try {
      const raw = window.localStorage.getItem(OPEN_STATE_KEY);
      if (raw === null) return false;
      return raw === "true";
    } catch (err) {
      console.warn("Failed to read open state from storage", err);
      return false;
    }
  });
  const [sessionId] = useState(providedSessionId);
  const STORAGE_KEY = `chat_widget_messages_${providedSessionId || "default"}`;

  const [messages, setMessages] = useState(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed))
        return parsed.map((m) => ({
          ...m,
          // ensure timestamps are Date objects or ISO strings as earlier code expects
          timestamp: m.timestamp ? new Date(m.timestamp) : new Date(),
        }));
      return [];
    } catch (err) {
      console.warn("Failed to parse messages from storage", err);
      return [];
    }
  });
  const [isTyping, setIsTyping] = useState(false);

  const messagesEndRef = useRef(null);
  const aiTypingTimeoutRef = useRef(null);
  const requestStartTimes = useRef(new Map());
  const TYPING_TIMEOUT = 30000;

  // Initialize frontend logger
  useEffect(() => {
    if (sessionId && backendUrl) {
      const httpUrl = backendUrl.replace(/^ws/, "http").replace(/^wss/, "https");
      initFrontendLogger(sessionId, httpUrl);
      frontendLogger.info("Frontend logger initialized", { sessionId, backendUrl: httpUrl });
    }
  }, [sessionId, backendUrl]);

  // Initialize error handler
  const { handleError, shouldShowError, errorMessage } = useErrorHandler({
    onError,
    onErrorReport: (errorInfo) => {
      frontendLogger.error("Error reported", errorInfo);
    },
  });

  // Memoized helper functions for better performance
  const startTypingTimeout = useCallback(() => {
    if (aiTypingTimeoutRef.current) {
      clearTimeout(aiTypingTimeoutRef.current);
      aiTypingTimeoutRef.current = null;
    }

    aiTypingTimeoutRef.current = setTimeout(() => {
      setIsTyping(false);
      setMessages((prev) => {
        const lastMessage = prev[prev.length - 1];
        if (lastMessage?.type === "assistant" && lastMessage.isStreaming) {
          return [
            ...prev.slice(0, -1),
            {
              ...lastMessage,
              isStreaming: false,
              interrupted: true,
              content:
                lastMessage.content +
                "\n\n(Ответ прерван из-за таймаута сервера)",
            },
          ];
        }
        return prev;
      });
    }, TYPING_TIMEOUT);
  }, []);

  const clearTypingTimeout = useCallback(() => {
    if (aiTypingTimeoutRef.current) {
      clearTimeout(aiTypingTimeoutRef.current);
      aiTypingTimeoutRef.current = null;
    }
  }, []);

  // User activity tracking with the new hook
  const sendUserActivity = useCallback(() => {
    try {
      const activityMsg = {
        type: "user_activity",
        session_id: sessionId,
        timestamp: new Date().toISOString(),
      };

      sendMessageWithQueue(activityMsg, { priority: "low" });
    } catch (err) {
      handleError(err, { context: "user_activity" });
    }
  }, [sessionId, handleError]);

  useUserActivityTracking(sendUserActivity, isOpen, 15000);

  // Memoized WebSocket event handlers
  const handleWebSocketConnect = useCallback(() => {
    setIsTyping(false);
    clearTypingTimeout();
  }, [clearTypingTimeout]);

  const handleWebSocketDisconnect = useCallback(() => {
    setMessages((prev) => {
      const lastMessage = prev[prev.length - 1];
      if (lastMessage?.isStreaming) {
        return [
          ...prev.slice(0, -1),
          {
            ...lastMessage,
            isStreaming: false,
            interrupted: true,
            content:
              lastMessage.content +
              "\n\n(Ответ прерван из-за разрыва соединения)",
          },
        ];
      }
      return prev;
    });
    setIsTyping(false);
    clearTypingTimeout();
  }, [clearTypingTimeout]);

  const handleWebSocketError = useCallback(
    (error) => {
      console.error("ChatWidget WebSocket error:", error);
      handleError(error, { context: "websocket" });
      setIsTyping(false);
      clearTypingTimeout();
    },
    [handleError, clearTypingTimeout]
  );

  const handleWebSocketMessage = useCallback(
    (message) => {
      try {
        console.log("[ChatWidget] Raw WebSocket message received", {
          has_data: !!message.data,
          data_type: typeof message.data,
          data_length: message.data?.length,
          data_preview: message.data?.substring(0, 200),
        });
        
        const data = JSON.parse(message.data);
        
        console.log("[ChatWidget] Parsed WebSocket message", {
          type: data.type,
          has_content: !!data.content,
          content_length: data.content?.length,
          has_product_cards: !!data.product_cards,
          product_cards_count: data.product_cards?.length || 0,
          has_message_metadata: !!data.message_metadata,
          has_metadata: !!data.metadata,
          message_metadata: data.message_metadata,
          metadata: data.metadata,
        });

        // Call onMessage callback if provided
        if (onMessage && data) {
          try {
            onMessage(data);
          } catch (err) {
            console.warn("Error in onMessage callback:", err);
          }
        }

        switch (data.type) {
          case "connection":
            console.log("Connection message received:", data);
            break;
          case "ai_response":
            try {
              // Логируем получение сообщения для отладки
              // ВАЖНО: metadata находится в message_metadata, а не metadata!
              const metadata = data.message_metadata || data.metadata || {};
              console.log("[ChatWidget] Received ai_response", {
                has_content: !!data.content,
                content_length: data.content?.length,
                product_cards_count: data.product_cards?.length || 0,
                navigation_info: !!data.navigation_info,
                metadata: metadata,
                has_message_metadata: !!data.message_metadata,
                has_metadata: !!data.metadata,
              });
              
              // Ограничиваем количество карточек на frontend для предотвращения зависания
              const MAX_CARDS = 20;
              let productCards = data.product_cards || null;
              if (productCards && Array.isArray(productCards) && productCards.length > MAX_CARDS) {
                console.warn(
                  `[ChatWidget] Limiting product cards from ${productCards.length} to ${MAX_CARDS}`
                );
                productCards = productCards.slice(0, MAX_CARDS);
              }
              
              if (metadata?.streaming) {
                if (data.content) {
                  setMessages((prev) => {
                    const lastMessage = prev[prev.length - 1];
                    if (
                      lastMessage?.type === "assistant" &&
                      lastMessage.isStreaming
                    ) {
                      return [
                        ...prev.slice(0, -1),
                        {
                          ...lastMessage,
                          content: lastMessage.content + data.content,
                          // keep/merge product cards and navigation info if they appear mid-stream
                          product_cards:
                            productCards || lastMessage.product_cards,
                          navigation_info:
                            data.navigation_info || lastMessage.navigation_info,
                        },
                      ];
                    } else {
                      return [
                        ...prev,
                        {
                          id: uuidv4(),
                          type: "assistant",
                          content: data.content,
                          timestamp: new Date(),
                          isStreaming: true,
                          interrupted: false,
                          product_cards: productCards || null,
                          navigation_info: data.navigation_info || null,
                        },
                      ];
                    }
                  });
                  setIsTyping(true);
                  startTypingTimeout();
                }
              } else if (metadata?.complete) {
                console.log("[ChatWidget] Processing complete message", {
                  metadata_complete: metadata?.complete,
                  content: data.content?.substring(0, 50),
                  product_cards_count: productCards?.length || 0,
                });
                setMessages((prev) => {
                  const lastMessage = prev[prev.length - 1];
                  console.log("[ChatWidget] Inside setMessages for complete", {
                    prev_length: prev.length,
                    last_message: lastMessage ? {
                      type: lastMessage.type,
                      isStreaming: lastMessage.isStreaming,
                    } : null,
                  });
                  if (lastMessage?.isStreaming) {
                    // Обновляем существующее streaming сообщение
                    console.log("[ChatWidget] Updating streaming message");
                    return [
                      ...prev.slice(0, -1),
                      {
                        ...lastMessage,
                        isStreaming: false,
                        interrupted: false,
                        // attach any final product cards/navigation info
                        product_cards:
                          productCards || lastMessage.product_cards,
                        navigation_info:
                          data.navigation_info || lastMessage.navigation_info,
                      },
                    ];
                  } else {
                    // Если нет streaming сообщения, добавляем новое сообщение
                    // Это важно для не-streaming ответов (как MySQL виджет)
                    console.log("[ChatWidget] Adding new message (no streaming)", {
                      content_length: data.content?.length || 0,
                      product_cards_count: productCards?.length || 0,
                    });
                    return [
                      ...prev,
                      {
                        id: uuidv4(),
                        type: "assistant",
                        content: data.content || "",
                        timestamp: new Date(),
                        isStreaming: false,
                        interrupted: false,
                        product_cards: productCards,
                        navigation_info: data.navigation_info || null,
                      },
                    ];
                  }
                });
                setIsTyping(false);
                clearTypingTimeout();
              } else {
                setMessages((prev) => [
                  ...prev,
                  {
                    id: uuidv4(),
                    type: "assistant",
                    content: data.content || "",
                    timestamp: new Date(),
                    isStreaming: false,
                    interrupted: false,
                    product_cards: productCards,
                    navigation_info: data.navigation_info || null,
                  },
                ]);
                setIsTyping(false);
                clearTypingTimeout();
              }
            } catch (error) {
              console.error("[ChatWidget] Error processing ai_response:", error, {
                data: data,
                error_message: error.message,
                error_stack: error.stack,
              });
              // Показываем сообщение об ошибке пользователю
              setMessages((prev) => [
                ...prev,
                {
                  id: uuidv4(),
                  type: "assistant",
                  content: "Произошла ошибка при обработке ответа. Попробуйте еще раз.",
                  timestamp: new Date(),
                  isStreaming: false,
                  interrupted: false,
                  product_cards: null,
                  navigation_info: null,
                },
              ]);
              setIsTyping(false);
              clearTypingTimeout();
            }
            break;
          case "confirm_clear_context":
            // Handle clear context confirmation message
            setMessages((prev) => [
              ...prev,
              {
                id: uuidv4(),
                type: "confirm_clear_context",
                content: data.content || "",
                timestamp: new Date(),
                message_metadata: data.message_metadata || {},
              },
            ]);
            setIsTyping(false);
            clearTypingTimeout();
            break;
          case "dialog_extraction_response":
            // Handle dialog extraction response with extracted fields and search button
            frontendLogger.info("dialog_extraction_response received", {
              content: data.content,
              content_length: data.content?.length,
              has_content: !!data.content,
              message_metadata: data.message_metadata,
              full_data: data,
            });
            
            // Add the new message and calculate response time in a single setMessages call
            setMessages((prev) => {
              // Calculate response time - find the last user message from current state
              const lastUserMessage = [...prev].reverse().find(m => m.type === "user");
              let messageMetadata = data.message_metadata || {};
              
              if (lastUserMessage && requestStartTimes.current.has(lastUserMessage.id)) {
                const startTime = requestStartTimes.current.get(lastUserMessage.id);
                const responseTime = (Date.now() - startTime) / 1000; // Convert to seconds
                requestStartTimes.current.delete(lastUserMessage.id);
                
                // Add response_time to metadata if not already present
                if (!messageMetadata.response_time) {
                  messageMetadata = { ...messageMetadata, response_time: responseTime };
                }
              }
              
              const newMessage = {
                id: uuidv4(),
                type: "dialog_extraction_response",
                content: data.content || "",
                timestamp: new Date(),
                isStreaming: false,
                interrupted: false,
                message_metadata: messageMetadata,
                product_cards: data.product_cards || null,
                navigation_info: data.navigation_info || null,
              };
              frontendLogger.debug("Adding message to state", newMessage);
              return [...prev, newMessage];
            });
            setIsTyping(false);
            clearTypingTimeout();
            break;
          case "error":
            const errorData = {
              id: uuidv4(),
              type: "error",
              content: data.error || data.content || "Произошла ошибка",
              timestamp: new Date(),
            };
            setMessages((prev) => [...prev, errorData]);
            handleError(new Error(errorData.content), {
              context: "websocket_message",
            });
            setIsTyping(false);
            clearTypingTimeout();
            break;
          default:
            console.warn("[ChatWidget] Unknown message type:", data.type, {
              full_data: data,
            });
            // Still add the message to state if it has content
            if (data.content) {
              setMessages((prev) => [
                ...prev,
                {
                  id: uuidv4(),
                  type: "assistant",
                  content: data.content || "",
                  timestamp: new Date(),
                  isStreaming: false,
                  interrupted: false,
                  product_cards: data.product_cards || null,
                  navigation_info: data.navigation_info || null,
                },
              ]);
              setIsTyping(false);
              clearTypingTimeout();
            }
            break;
        }
      } catch (error) {
        handleError(error, {
          context: "message_parsing",
          rawMessage: message.data,
        });
        setIsTyping(false);
        clearTypingTimeout();
      }
    },
    [startTypingTimeout, clearTypingTimeout, handleError]
  );

  // Stable handlers to prevent unnecessary reconnections
  const stableOnMessageSent = useCallback((messageId, success) => {
    // log only if needed for debugging
    if (!success) {
      console.log(`Message ${messageId} failed to send`);
    }
  }, []);

  const stableOnMessageQueued = useCallback((messageId) => {
    // log only if needed for debugging
    console.debug(`Message ${messageId} queued`);
  }, []);

  // Memoized WebSocket options to prevent unnecessary reconnections
  const webSocketOptions = useMemo(
    () => ({
      sessionId,
      onMessage: handleWebSocketMessage,
      onConnect: handleWebSocketConnect,
      onDisconnect: handleWebSocketDisconnect,
      onError: handleWebSocketError,
      onMessageSent: stableOnMessageSent,
      onMessageQueued: stableOnMessageQueued,
      heartbeatInterval: 15000,
      maxQueueSize: 50,
      messageRetryAttempts: 3,
    }),
    [
      sessionId,
      handleWebSocketMessage,
      handleWebSocketConnect,
      handleWebSocketDisconnect,
      handleWebSocketError,
      stableOnMessageSent,
      stableOnMessageQueued,
      onMessage,
    ]
  );

  // WebSocket connection with enhanced features
  const {
    sendMessageWithQueue,
    connectionStatus,
    queuedMessagesCount,
    isProcessingQueue,
  } = useWebSocket(`${backendUrl}/ws/${sessionId}`, webSocketOptions);

  // Simplified and optimized message sending
  const handleSendMessage = useCallback(
    (messageContent) => {
      if (!messageContent.trim()) {
        console.log("Cannot send empty message");
        return;
      }

      console.log("Sending user message:", messageContent);

      // Track request start time for response time metrics
      const requestId = uuidv4();
      requestStartTimes.current.set(requestId, Date.now());

      // Add user message to UI immediately
      const userMessage = {
        id: requestId,
        type: "user",
        content: messageContent.trim(),
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMessage]);
      setIsTyping(true);
      startTypingTimeout();

      // Prepare message data
      const messageData = {
        type: "user_message",
        content: messageContent.trim(),
        session_id: sessionId,
        message_metadata: { timestamp: new Date().toISOString() },
      };

      // Send via enhanced WebSocket with automatic queuing
      sendMessageWithQueue(messageData, {
        id: userMessage.id,
        priority: "normal",
      })
        .then((result) => {
          if (result.queued) {
            console.debug("Message queued for later sending");
          }
        })
        .catch((error) => {
          handleError(error, {
            context: "send_message",
            messageId: userMessage.id,
          });
        });

      // Send user activity
      sendUserActivity();
    },
    [
      sessionId,
      sendMessageWithQueue,
      startTypingTimeout,
      sendUserActivity,
      handleError,
    ]
  );

  // Handle start search command for dialog extraction
  const handleStartSearch = useCallback(() => {
    frontendLogger.info("User clicked start search button", {
      sessionId,
      timestamp: new Date().toISOString(),
    });

    // Prepare start_search command
    const searchCommand = {
      type: "start_search",
      session_id: sessionId,
      message_metadata: { timestamp: new Date().toISOString() },
    };

    frontendLogger.debug("Sending start_search command", searchCommand);

    // Send via WebSocket
    sendMessageWithQueue(searchCommand, {
      id: uuidv4(),
      priority: "high",
    })
      .then((result) => {
        frontendLogger.info("start_search command sent", {
          queued: result.queued,
          result,
        });
        if (result.queued) {
          frontendLogger.warn("Search command queued for later sending");
        }
        setIsTyping(true);
        startTypingTimeout();
      })
      .catch((error) => {
        frontendLogger.error("Error sending start_search command", {
          error: error.message,
          stack: error.stack,
        });
        handleError(error, {
          context: "start_search",
        });
      });
  }, [sessionId, sendMessageWithQueue, startTypingTimeout, handleError]);

  // Memoized handlers for chat controls
  const handleToggleChat = useCallback(() => {
    setIsOpen((prev) => !prev);
  }, []);

  const handleCloseChat = useCallback(() => {
    setIsOpen(false);
  }, []);

  const handleClearHistory = useCallback(() => {
    try {
      setMessages([]);
      window.localStorage.removeItem(STORAGE_KEY);
    } catch (err) {
      console.warn("Failed to clear messages from storage", err);
    }
  }, [STORAGE_KEY]);

  // Auto-scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Persist messages to localStorage when they change
  useEffect(() => {
    try {
      // Serialize dates to ISO strings
      const serializable = messages.map((m) => ({
        ...m,
        timestamp: m.timestamp
          ? new Date(m.timestamp).toISOString()
          : new Date().toISOString(),
      }));
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(serializable));
    } catch (err) {
      console.warn("Failed to persist messages to storage", err);
    }
  }, [messages, STORAGE_KEY]);

  // Send activity when chat opens
  useEffect(() => {
    if (isOpen) {
      sendUserActivity();
    }
  }, [isOpen, sendUserActivity]);

  // Persist open/closed state to localStorage
  useEffect(() => {
    try {
      window.localStorage.setItem(OPEN_STATE_KEY, isOpen ? "true" : "false");
    } catch (err) {
      console.warn("Failed to persist open state to storage", err);
    }
  }, [isOpen, OPEN_STATE_KEY]);

  return (
    <WidgetContainer position={position}>
      {isOpen && (
        <>
          {shouldShowError && (
            <StatusIndicator style={{ color: "#ff4757" }}>
              {errorMessage}
            </StatusIndicator>
          )}
          {queuedMessagesCount > 0 && (
            <StatusIndicator style={{ color: "#ffa502" }}>
              {queuedMessagesCount} сообщений в очереди
              {isProcessingQueue && " (отправка...)"}
            </StatusIndicator>
          )}
          <ChatWindow
            isOpen={isOpen}
            messages={messages}
            isTyping={isTyping}
            connectionStatus={connectionStatus}
            onSendMessage={handleSendMessage}
            onStartSearch={handleStartSearch}
            onClose={handleCloseChat}
            onClearHistory={handleClearHistory}
            messagesEndRef={messagesEndRef}
          />
        </>
      )}
      <ChatToggleButton
        isOpen={isOpen}
        onClick={handleToggleChat}
        connectionStatus={connectionStatus}
        hasNewMessages={false} // TODO: implement new message detection
      />
    </WidgetContainer>
  );
};
export default ChatWidget;
