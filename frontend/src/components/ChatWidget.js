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
import { getApiUrl } from "../config/config";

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
  const OPEN_STATE_KEY = `chat_widget_open_${providedSessionId || "default"}`;

  const [isOpen, setIsOpen] = useState(() => {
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
        return parsed.map((m) => {
          const msg = {
            ...m,
            // ensure timestamps are Date objects or ISO strings as earlier code expects
            timestamp: m.timestamp ? new Date(m.timestamp) : new Date(),
          };

          // Quick-fix: blob: URLs are only valid within the creating document.
          // When restoring from localStorage in a new tab the blob URL may be
          // invalid or cause security errors. Replace with null and mark as broken.
          try {
            if (
              typeof msg.imageData === "string" &&
              msg.imageData.startsWith("blob:")
            ) {
              msg.imageData = null;
              msg.imageBroken = true;
            }
          } catch (err) {
            // If anything goes wrong, keep message but avoid throwing during init
          }

          return msg;
        });
      return [];
    } catch (err) {
      console.warn("Failed to parse messages from storage", err);
      return [];
    }
  });
  const [isTyping, setIsTyping] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(() => {
    try {
      const raw = window.localStorage.getItem(
        `chat_widget_tts_${providedSessionId || "default"}`
      );
      return raw === "true";
    } catch (err) {
      console.warn("Failed to read TTS state from storage", err);
      return false;
    }
  });

  const messagesEndRef = useRef(null);
  const aiTypingTimeoutRef = useRef(null);
  const currentAudioRef = useRef(null);
  const currentAudioUrlRef = useRef(null);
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

  const stopAudioPlayback = useCallback(() => {
    try {
      if (currentAudioRef.current) {
        try {
          currentAudioRef.current.pause();
        } catch (err) {
          // ignore individual pause error
        }
        try {
          currentAudioRef.current.currentTime = 0;
        } catch (err) {
          // ignore
        }
        try {
          currentAudioRef.current.src = "";
        } catch (err) {
          // ignore
        }
        currentAudioRef.current = null;
      }

      if (currentAudioUrlRef.current) {
        try {
          URL.revokeObjectURL(currentAudioUrlRef.current);
        } catch (err) {
          // ignore
        }
        currentAudioUrlRef.current = null;
      }
    } catch (err) {
      console.warn("Failed to stop audio playback", err);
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

  const playTTSAudio = useCallback(
    async (text) => {
      if (!ttsEnabled || !text.trim()) return;

      try {
        // Stop any currently playing audio before starting a new one
        stopAudioPlayback();

        const synthesizeUrl = getApiUrl("/synthesize");
        console.log("TTS API URL:", synthesizeUrl);
        const response = await fetch(synthesizeUrl, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            text: text.trim(),
            voice: "alena",
            lang: "ru-RU",
            format: "oggopus",
          }),
        });

        if (!response.ok) {
          throw new Error(`TTS request failed: ${response.status}`);
        }

        const audioBlob = await response.blob();
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);

        // remember current audio to allow stopping from other UI actions
        currentAudioRef.current = audio;
        currentAudioUrlRef.current = audioUrl;

        audio.onended = () => {
          try {
            if (currentAudioUrlRef.current === audioUrl) {
              URL.revokeObjectURL(audioUrl);
              currentAudioUrlRef.current = null;
            }
          } catch (err) {
            // ignore
          }
          currentAudioRef.current = null;
        };

        audio.onerror = (error) => {
          console.error("Audio playback error:", error);
          try {
            if (currentAudioUrlRef.current === audioUrl) {
              URL.revokeObjectURL(audioUrl);
              currentAudioUrlRef.current = null;
            }
          } catch (err) {
            // ignore
          }
          currentAudioRef.current = null;
        };

        await audio.play();
      } catch (error) {
        console.error("TTS error:", error);
        handleError(error, { context: "tts_playback" });
      }
    },
    [ttsEnabled, handleError, stopAudioPlayback]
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
                        // keep/merge product cards and navigation info if they appear mid-stream
                        product_cards:
                          data.product_cards || lastMessage.product_cards,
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
                        product_cards: data.product_cards || null,
                        navigation_info: data.navigation_info || null,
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
                  const completedMessage = {
                    ...lastMessage,
                    isStreaming: false,
                    interrupted: false,
                    // attach any final product cards/navigation info
                    product_cards:
                      data.product_cards || lastMessage.product_cards,
                    navigation_info:
                      data.navigation_info || lastMessage.navigation_info,
                  };

                  // Play TTS for completed message
                  if (ttsEnabled && completedMessage.content) {
                    playTTSAudio(completedMessage.content);
                  }

                  return [...prev.slice(0, -1), completedMessage];
                }
                return prev;
              });
              setIsTyping(false);
              clearTypingTimeout();
            } else {
              const newMessage = {
                id: uuidv4(),
                type: "assistant",
                content: data.content || "",
                timestamp: new Date(),
                isStreaming: false,
                interrupted: false,
                product_cards: data.product_cards || null,
                navigation_info: data.navigation_info || null,
              };

              setMessages((prev) => [...prev, newMessage]);

              // Play TTS for non-streaming message
              if (ttsEnabled && newMessage.content) {
                playTTSAudio(newMessage.content);
              }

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
    [
      startTypingTimeout,
      clearTypingTimeout,
      handleError,
      ttsEnabled,
      playTTSAudio,
    ]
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

  const addLocalMessage = useCallback(
    (messageContent, additionalData = {}) => {
      if (
        !messageContent ||
        (typeof messageContent === "string" && !messageContent.trim())
      )
        return;

      // Support both string and object formats
      const content =
        typeof messageContent === "string"
          ? messageContent.trim()
          : messageContent.content?.trim();
      if (!content) return;

      const userMessage = {
        id: uuidv4(),
        type: "user",
        content: content,
        timestamp: new Date(),
        ...additionalData,
        ...(typeof messageContent === "object" ? messageContent : {}),
      };
      setMessages((prev) => [...prev, userMessage]);
    },
    [setMessages]
  );

  // Function to start typing indicator (for image uploads)
  const handleStartTyping = useCallback(() => {
    setIsTyping(true);
    startTypingTimeout();
  }, [startTypingTimeout]);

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

  const handleToggleTTS = useCallback(() => {
    setTtsEnabled((prev) => {
      const newValue = !prev;
      try {
        window.localStorage.setItem(
          `chat_widget_tts_${providedSessionId || "default"}`,
          newValue ? "true" : "false"
        );
      } catch (err) {
        console.warn("Failed to persist TTS state to storage", err);
      }
      return newValue;
    });
  }, [providedSessionId]);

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

  // Cleanup audio on unmount
  useEffect(() => {
    return () => {
      try {
        stopAudioPlayback();
      } catch (err) {
        // ignore
      }
    };
  }, [stopAudioPlayback]);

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
            onLocalMessage={addLocalMessage}
            onClose={handleCloseChat}
            onClearHistory={handleClearHistory}
            messagesEndRef={messagesEndRef}
            ttsEnabled={ttsEnabled}
            onToggleTTS={handleToggleTTS}
            onAnyButtonClick={stopAudioPlayback}
            sessionId={sessionId}
            onStartTyping={handleStartTyping}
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
