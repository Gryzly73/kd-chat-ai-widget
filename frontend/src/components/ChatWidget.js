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

const WidgetContainer = styled.div`
  position: fixed;
  bottom: ${(props) => props.theme.spacing.xl};
  right: ${(props) => props.theme.spacing.xl};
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
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [sessionId] = useState(providedSessionId);
  const [messages, setMessages] = useState([]);
  const [isTyping, setIsTyping] = useState(false);

  const messagesEndRef = useRef(null);
  const aiTypingTimeoutRef = useRef(null);
  const TYPING_TIMEOUT = 30000;

  // Initialize error handler
  const { handleError, shouldShowError, errorMessage } = useErrorHandler({
    onError,
    onErrorReport: (errorInfo) => {
      console.log("Error reported:", errorInfo);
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
        const data = JSON.parse(message.data);

        switch (data.type) {
          case "connection":
            console.log("Connection message received:", data);
            break;
          case "ai_response":
            if (data.metadata?.streaming) {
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
                      },
                    ];
                  }
                });
                setIsTyping(true);
                startTypingTimeout();
              }
            } else if (data.metadata?.complete) {
              setMessages((prev) => {
                const lastMessage = prev[prev.length - 1];
                if (lastMessage?.isStreaming) {
                  return [
                    ...prev.slice(0, -1),
                    { ...lastMessage, isStreaming: false, interrupted: false },
                  ];
                }
                return prev;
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
                },
              ]);
              setIsTyping(false);
              clearTypingTimeout();
            }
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
            console.log("Unknown message type:", data.type, data);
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

      // Add user message to UI immediately
      const userMessage = {
        id: uuidv4(),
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

  // Memoized handlers for chat controls
  const handleToggleChat = useCallback(() => {
    setIsOpen((prev) => !prev);
  }, []);

  const handleCloseChat = useCallback(() => {
    setIsOpen(false);
  }, []);

  // Auto-scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Send activity when chat opens
  useEffect(() => {
    if (isOpen) {
      sendUserActivity();
    }
  }, [isOpen, sendUserActivity]);

  return (
    <WidgetContainer>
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
            onClose={handleCloseChat}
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
