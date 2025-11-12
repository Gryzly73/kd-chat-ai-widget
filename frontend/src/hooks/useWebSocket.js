import { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { v4 as uuidv4 } from "uuid";
import { useErrorHandler } from "./useErrorHandler";

/**
 * Enhanced WebSocket hook with unified message queue, error handling and retry logic
 * Handles connection management, message queuing, and automatic retries
 */
export const useWebSocket = (url, options = {}) => {
  const {
    onMessage,
    onConnect,
    onDisconnect,
    onError,
    onMessageSent,
    onMessageQueued,
    reconnectAttempts = 5,
    reconnectInterval = 3000,
    maxReconnectInterval = 30000,
    sessionId,
    heartbeatInterval = 15000,
    maxQueueSize = 50,
    messageRetryAttempts = 3,
  } = options;

  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [reconnectCount, setReconnectCount] = useState(0);
  const [queuedMessagesCount, setQueuedMessagesCount] = useState(0);
  const [isProcessingQueue, setIsProcessingQueue] = useState(false);

  const ws = useRef(null);
  const reconnectTimer = useRef(null);
  const heartbeatTimer = useRef(null);
  const shouldReconnect = useRef(true);
  const optionsRef = useRef(options);
  const messageQueue = useRef([]);
  const processingQueueRef = useRef(false);
  const messageRetryTimers = useRef(new Map());
  const isConnecting = useRef(false); // flag to prevent multiple connections

  // Enhanced error handling
  const { handleError, executeWithErrorHandling } = useErrorHandler({
    onError,
    retryOptions: { maxAttempts: messageRetryAttempts },
  });

  useEffect(() => {
    optionsRef.current = options;
  }, [options]);

  /** Start heartbeat to keep connection alive */
  const startHeartbeat = useCallback(() => {
    clearHeartbeat();
    heartbeatTimer.current = setInterval(() => {
      if (ws.current && ws.current.readyState === WebSocket.OPEN) {
        try {
          ws.current.send("__ping__");
        } catch (err) {
          console.error("Failed to send heartbeat:", err);
          if (optionsRef.current.onError) optionsRef.current.onError(err);
        }
      }
    }, heartbeatInterval);
  }, [heartbeatInterval]);

  /** Clear heartbeat timer */
  const clearHeartbeat = useCallback(() => {
    if (heartbeatTimer.current) {
      clearInterval(heartbeatTimer.current);
      heartbeatTimer.current = null;
    }
  }, []);

  /** Enhanced message queue processing with retry logic */
  const processMessageQueue = useCallback(async () => {
    if (
      processingQueueRef.current ||
      !ws.current ||
      ws.current.readyState !== WebSocket.OPEN ||
      messageQueue.current.length === 0
    ) {
      return;
    }

    processingQueueRef.current = true;
    setIsProcessingQueue(true);

    const messagesToProcess = [...messageQueue.current];
    messageQueue.current = [];
    setQueuedMessagesCount(0);

    for (const queuedMessage of messagesToProcess) {
      try {
        await sendMessageDirectly(queuedMessage);

        // Notify about successful send
        if (optionsRef.current.onMessageSent) {
          optionsRef.current.onMessageSent(queuedMessage.id, true);
        }
      } catch (error) {
        // Handle retry logic for individual messages
        if (queuedMessage.retryCount < messageRetryAttempts) {
          const updatedMessage = {
            ...queuedMessage,
            retryCount: queuedMessage.retryCount + 1,
            lastAttempt: Date.now(),
          };

          // Re-queue with exponential backoff
          const retryDelay = Math.min(
            1000 * Math.pow(2, updatedMessage.retryCount),
            10000
          );

          setTimeout(() => {
            messageQueue.current.push(updatedMessage);
            setQueuedMessagesCount((prev) => prev + 1);
            processMessageQueue();
          }, retryDelay);
        } else {
          // Max retries exceeded
          handleError(error, {
            messageId: queuedMessage.id,
            context: "message_queue_processing",
          });

          if (optionsRef.current.onMessageSent) {
            optionsRef.current.onMessageSent(queuedMessage.id, false);
          }
        }
      }
    }

    processingQueueRef.current = false;
    setIsProcessingQueue(false);
  }, [handleError]);

  /** Send message directly through WebSocket */
  const sendMessageDirectly = useCallback(async (messageData) => {
    return new Promise((resolve, reject) => {
      if (!ws.current || ws.current.readyState !== WebSocket.OPEN) {
        reject(new Error("WebSocket not connected"));
        return;
      }

      try {
        // Extract the actual message from messageData wrapper
        const actualMessage = messageData.data || messageData;
        const messageString =
          typeof actualMessage === "string"
            ? actualMessage
            : JSON.stringify(actualMessage);
        
        // DEBUG: Log start_search commands
        if (actualMessage && actualMessage.type === "start_search") {
          console.log("[useWebSocket] Sending start_search command:", {
            messageData,
            actualMessage,
            messageString,
            readyState: ws.current.readyState,
          });
        }
        
        ws.current.send(messageString);
        resolve(true);
      } catch (error) {
        reject(error);
      }
    });
  }, []);

  const connect = useCallback(() => {
    // Prevent multiple connection attempts
    if (isConnecting.current) {
      console.log("Connection already in progress, skipping");
      return;
    }

    isConnecting.current = true;

    // Clean up previous connection with waiting for it to be fully closed
    if (ws.current) {
      const currentWs = ws.current;
      currentWs.onopen = null;
      currentWs.onmessage = null;
      currentWs.onclose = null;
      currentWs.onerror = null;

      if (
        currentWs.readyState === WebSocket.CONNECTING ||
        currentWs.readyState === WebSocket.OPEN
      ) {
        currentWs.close(1000, "Creating new connection");
      }
      ws.current = null;
    }

    try {
      setConnectionStatus("connecting");
      ws.current = new WebSocket(url);

      ws.current.onopen = () => {
        console.log("WebSocket connected");
        setConnectionStatus("connected");
        setReconnectCount(0);
        isConnecting.current = false; // reset flag after successful connection

        // Start heartbeat
        startHeartbeat();

        // call onConnect if it is defined
        if (optionsRef.current.onConnect) {
          optionsRef.current.onConnect();
        }

        // send reconnect message only if this is not the first connection
        if (reconnectCount > 0 && sessionId) {
          try {
            ws.current.send(
              JSON.stringify({
                type: "reconnect",
                session_id: sessionId,
              })
            );
          } catch (err) {
            console.error("Failed to send reconnect message:", err);
          }
        }

        processMessageQueue();
      };

      ws.current.onmessage = (message) => {
        if (typeof message.data === "string" && message.data === "__ping__") {
          try {
            if (ws.current && ws.current.readyState === WebSocket.OPEN) {
              ws.current.send("__pong__");
              return;
            }
          } catch (err) {
            console.error("Failed to send __pong__ reply:", err);
            if (optionsRef.current.onError) optionsRef.current.onError(err);
            return;
          }
        }

        if (typeof message.data === "string" && message.data === "__pong__") {
          // Server responded to our ping, connection is alive
          return;
        }

        if (optionsRef.current.onMessage)
          optionsRef.current.onMessage(message);
      };

      ws.current.onclose = (event) => {
        console.log("WebSocket disconnected:", event.code, event.reason);
        setConnectionStatus("disconnected");
        clearHeartbeat();
        isConnecting.current = false; // reset flag after connection is closed

        // call onDisconnect if it is defined
        if (optionsRef.current.onDisconnect) {
          optionsRef.current.onDisconnect(event);
        }

        if (
          shouldReconnect.current &&
          reconnectCount < reconnectAttempts &&
          event.code !== 1000
        ) {
          const delay = Math.min(
            reconnectInterval * Math.pow(2, reconnectCount),
            maxReconnectInterval
          );
          reconnectTimer.current = setTimeout(() => {
            console.log(
              `Attempting to reconnect... (${
                reconnectCount + 1
              }/${reconnectAttempts}), next in ${delay}ms`
            );
            setReconnectCount((prev) => prev + 1);
            connect();
          }, delay);
        }
      };

      ws.current.onerror = (error) => {
        console.error("WebSocket error:", error);
        setConnectionStatus("error");
        clearHeartbeat();
        isConnecting.current = false; // reset flag after error
        if (optionsRef.current.onError) optionsRef.current.onError(error);
      };
    } catch (err) {
      console.error("Failed to create WebSocket:", err);
      setConnectionStatus("error");
      clearHeartbeat();
      isConnecting.current = false; // reset flag after error
      if (optionsRef.current.onError) optionsRef.current.onError(err);
    }
  }, [
    url,
    reconnectCount,
    reconnectAttempts,
    reconnectInterval,
    maxReconnectInterval,
    sessionId,
    startHeartbeat,
  ]);

  /** Enhanced message sending with automatic queuing and retry */
  const sendMessageWithQueue = useCallback(
    (message, options = {}) => {
      const messageData = {
        id: options.id || uuidv4(),
        data: message,
        timestamp: Date.now(),
        retryCount: 0,
        priority: options.priority || "normal",
        maxRetries: options.maxRetries || messageRetryAttempts,
        ...options,
      };

      // Try to send immediately if connected
      if (ws.current && ws.current.readyState === WebSocket.OPEN) {
        return executeWithErrorHandling(
          () => sendMessageDirectly(messageData),
          { messageId: messageData.id, context: "direct_send" }
        )
          .then((result) => {
            if (result && !result.error) {
              if (optionsRef.current.onMessageSent) {
                optionsRef.current.onMessageSent(messageData.id, true);
              }
              return { sent: true, messageId: messageData.id };
            } else {
              // Failed to send, queue the message
              return queueMessage(messageData);
            }
          })
          .catch(() => {
            // Error in sending, queue the message
            return queueMessage(messageData);
          });
      } else {
        // Not connected, queue immediately
        return queueMessage(messageData);
      }
    },
    [executeWithErrorHandling, sendMessageDirectly]
  );

  /** Queue a message for later sending */
  const queueMessage = useCallback(
    (messageData) => {
      // Check queue size limit
      if (messageQueue.current.length >= maxQueueSize) {
        console.warn("Message queue is full, removing oldest message");
        const removedMessage = messageQueue.current.shift();
        if (optionsRef.current.onMessageSent) {
          optionsRef.current.onMessageSent(removedMessage.id, false);
        }
      }

      messageQueue.current.push(messageData);
      setQueuedMessagesCount(messageQueue.current.length);

      // Notify about queuing
      if (optionsRef.current.onMessageQueued) {
        optionsRef.current.onMessageQueued(messageData.id);
      }

      // Try to reconnect if not connected
      if (!ws.current || ws.current.readyState === WebSocket.CLOSED) {
        connect();
      }

      return { queued: true, messageId: messageData.id };
    },
    [connect]
  );

  /** Legacy sendMessage for backward compatibility */
  const sendMessage = useCallback(
    (message) => {
      const result = sendMessageWithQueue(message);

      if (result && typeof result.then === "function") {
        return result.then((res) => res.sent || res.queued).catch(() => false);
      }

      return result.sent || result.queued || false;
    },
    [sendMessageWithQueue]
  );

  const disconnect = useCallback(() => {
    shouldReconnect.current = false;
    isConnecting.current = false; // reset flag after disconnection
    clearHeartbeat();
    if (reconnectTimer.current) {
      clearTimeout(reconnectTimer.current);
    }
    if (ws.current) {
      ws.current.close(1000, "Manual disconnect");
    }
  }, [clearHeartbeat]);

  useEffect(() => {
    connect();
    return () => {
      disconnect();
    };
  }, [url]); // remove dependencies from connect and disconnect to avoid unnecessary reconnections

  // Clear all timers on unmount
  useEffect(() => {
    return () => {
      messageRetryTimers.current.forEach((timer) => clearTimeout(timer));
      messageRetryTimers.current.clear();
    };
  }, []);

  // Memoized return object to prevent unnecessary re-renders
  return useMemo(
    () => ({
      // Connection state
      connectionStatus,
      reconnectCount,
      queuedMessagesCount,
      isProcessingQueue,

      // Message sending methods
      sendMessage, // Legacy method
      sendMessageWithQueue, // Enhanced method with queuing

      // Queue management
      processMessageQueue,

      // Connection control
      disconnect,

      // Status helpers
      isConnected: connectionStatus === "connected",
      isConnecting: connectionStatus === "connecting",
      hasQueuedMessages: queuedMessagesCount > 0,
    }),
    [
      connectionStatus,
      reconnectCount,
      queuedMessagesCount,
      isProcessingQueue,
      sendMessage,
      sendMessageWithQueue,
      processMessageQueue,
      disconnect,
    ]
  );
};
