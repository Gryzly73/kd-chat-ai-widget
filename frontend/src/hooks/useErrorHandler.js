import { useState, useCallback, useRef } from "react";
import {
  classifyError,
  formatErrorMessage,
  logError,
  withRetry,
  ERROR_SEVERITY,
} from "../utils/errorHandler";

/**
 * Unified error handling hook for the chat widget
 * Provides error classification, user notifications, and retry mechanisms
 */
export const useErrorHandler = (options = {}) => {
  const {
    onError,
    onErrorReport,
    showNotifications = true,
    retryOptions = { maxAttempts: 3 },
  } = options;

  const [currentError, setCurrentError] = useState(null);
  const [isRetrying, setIsRetrying] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const errorTimeoutRef = useRef(null);

  // Clear error after timeout
  const clearError = useCallback((delay = 5000) => {
    if (errorTimeoutRef.current) {
      clearTimeout(errorTimeoutRef.current);
    }

    errorTimeoutRef.current = setTimeout(() => {
      setCurrentError(null);
      setRetryCount(0);
    }, delay);
  }, []);

  // Handle error with classification and user notification
  const handleError = useCallback(
    (error, context = {}) => {
      const classification = classifyError(error);
      const userMessage = formatErrorMessage(error, true);
      const errorInfo = logError(
        error,
        { ...context, onErrorReport },
        "error"
      );

      const errorData = {
        ...errorInfo,
        userMessage,
        classification,
        context,
      };

      setCurrentError(errorData);

      // Call external error handler if provided
      if (onError) {
        onError(errorData);
      }

      // Auto-clear non-critical errors
      if (classification.severity !== ERROR_SEVERITY.CRITICAL) {
        clearError();
      }

      return errorData;
    },
    [onError, onErrorReport, clearError]
  );

  // Execute operation with error handling and retry
  const executeWithErrorHandling = useCallback(
    async (operation, context = {}, customRetryOptions = {}) => {
      const finalRetryOptions = { ...retryOptions, ...customRetryOptions };

      try {
        setIsRetrying(false);
        const result = await withRetry(
          operation,
          finalRetryOptions.maxAttempts,
          (error, attempt, delay) => {
            setIsRetrying(true);
            setRetryCount(attempt);

            // Log retry attempt
            console.log(
              `Retry attempt ${attempt}/${finalRetryOptions.maxAttempts} in ${delay}ms`,
              {
                error: error.message,
                context,
              }
            );
          },
          finalRetryOptions.shouldRetry
        );

        // Clear error state on success
        setCurrentError(null);
        setIsRetrying(false);
        setRetryCount(0);

        return result;
      } catch (error) {
        setIsRetrying(false);
        return handleError(error, context);
      }
    },
    [handleError, retryOptions]
  );

  // Wrapper for async operations
  const wrapAsync = useCallback(
    (asyncFn, context = {}) => {
      return async (...args) => {
        return executeWithErrorHandling(() => asyncFn(...args), context);
      };
    },
    [executeWithErrorHandling]
  );

  // Manual retry of last failed operation
  const retry = useCallback(
    async (operation, context = {}) => {
      if (!operation) {
        console.warn("No operation provided for retry");
        return;
      }

      return executeWithErrorHandling(operation, {
        ...context,
        isManualRetry: true,
      });
    },
    [executeWithErrorHandling]
  );

  // Clear current error manually
  const dismissError = useCallback(() => {
    setCurrentError(null);
    setRetryCount(0);
    setIsRetrying(false);

    if (errorTimeoutRef.current) {
      clearTimeout(errorTimeoutRef.current);
      errorTimeoutRef.current = null;
    }
  }, []);

  // Check if specific error type is active
  const hasErrorType = useCallback(
    (errorType) => {
      return currentError?.classification?.type === errorType;
    },
    [currentError]
  );

  // Check if error has specific severity
  const hasErrorSeverity = useCallback(
    (severity) => {
      return currentError?.classification?.severity === severity;
    },
    [currentError]
  );

  return {
    // State
    currentError,
    isRetrying,
    retryCount,
    hasError: !!currentError,

    // Methods
    handleError,
    executeWithErrorHandling,
    wrapAsync,
    retry,
    dismissError,
    clearError,

    // Helpers
    hasErrorType,
    hasErrorSeverity,

    // Computed values
    shouldShowError: showNotifications && !!currentError,
    errorMessage: currentError?.userMessage,
    errorSeverity: currentError?.classification?.severity,
  };
};
