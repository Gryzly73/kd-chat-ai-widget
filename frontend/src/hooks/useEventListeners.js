import { useEffect, useCallback, useMemo, useRef } from "react";

/**
 * Throttle function to limit event handler calls
 */
const throttle = (func, limit) => {
  let inThrottle;
  return function (...args) {
    if (!inThrottle) {
      func.apply(this, args);
      inThrottle = true;
      setTimeout(() => (inThrottle = false), limit);
    }
  };
};

/**
 * Debounce function to delay event handler calls
 */
const debounce = (func, delay) => {
  let timeoutId;
  return function (...args) {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => func.apply(this, args), delay);
  };
};

/**
 * Hook for managing multiple event listeners with automatic cleanup
 * Supports throttling and debouncing of event handlers
 */
export const useEventListeners = (events, dependencies = []) => {
  const handlersRef = useRef([]);

  useEffect(() => {
    // Clean up previous handlers
    handlersRef.current.forEach(({ target, event, handler, options }) => {
      target.removeEventListener(event, handler, options);
    });
    handlersRef.current = [];

    // Add new handlers
    const newHandlers = events.map(({ target, event, handler, options }) => {
      const actualTarget = target || window;
      actualTarget.addEventListener(event, handler, options);
      return { target: actualTarget, event, handler, options };
    });

    handlersRef.current = newHandlers;

    // Cleanup function
    return () => {
      handlersRef.current.forEach(({ target, event, handler, options }) => {
        target.removeEventListener(event, handler, options);
      });
      handlersRef.current = [];
    };
  }, dependencies);
};

/**
 * Hook for throttled event listeners
 * Useful for high-frequency events like mousemove, scroll, resize
 */
export const useThrottledEventListeners = (
  events,
  throttleDelay = 100,
  dependencies = []
) => {
  const throttledEvents = useMemo(
    () =>
      events.map((event) => ({
        ...event,
        handler: throttle(event.handler, throttleDelay),
      })),
    [events, throttleDelay]
  );

  useEventListeners(throttledEvents, dependencies);
};

/**
 * Hook for debounced event listeners
 * Useful for events that should only fire after user stops interacting
 */
export const useDebouncedEventListeners = (
  events,
  debounceDelay = 300,
  dependencies = []
) => {
  const debouncedEvents = useMemo(
    () =>
      events.map((event) => ({
        ...event,
        handler: debounce(event.handler, debounceDelay),
      })),
    [events, debounceDelay]
  );

  useEventListeners(debouncedEvents, dependencies);
};

/**
 * Hook for user activity tracking with automatic throttling
 * Commonly used for chat widgets to track user engagement
 */
export const useUserActivityTracking = (
  onActivity,
  isActive = true,
  throttleDelay = 15000
) => {
  const throttledActivity = useMemo(
    () => throttle(onActivity, throttleDelay),
    [onActivity, throttleDelay]
  );

  const activityEvents = useMemo(
    () => [
      { event: "mousemove", handler: throttledActivity },
      { event: "keydown", handler: throttledActivity },
      { event: "touchstart", handler: throttledActivity },
      { event: "scroll", handler: throttledActivity },
      { event: "click", handler: throttledActivity },
    ],
    [throttledActivity]
  );

  useEventListeners(isActive ? activityEvents : [], [
    isActive,
    throttledActivity,
  ]);
};

/**
 * Hook for window/document event listeners with safety checks
 */
export const useWindowEventListeners = (events, dependencies = []) => {
  const safeEvents = useMemo(
    () =>
      events.map((event) => ({
        target: window,
        ...event,
      })),
    [events]
  );

  useEventListeners(safeEvents, dependencies);
};

/**
 * Hook for keyboard event handling with key combinations
 */
export const useKeyboardShortcuts = (shortcuts, dependencies = []) => {
  const handleKeyDown = useCallback(
    (event) => {
      shortcuts.forEach(({ keys, handler, preventDefault = true }) => {
        const keysPressed = Array.isArray(keys) ? keys : [keys];
        const modifierMatch =
          (!keysPressed.includes("ctrl") || event.ctrlKey) &&
          (!keysPressed.includes("shift") || event.shiftKey) &&
          (!keysPressed.includes("alt") || event.altKey) &&
          (!keysPressed.includes("meta") || event.metaKey);

        const keyMatch = keysPressed.some(
          (key) =>
            key.toLowerCase() === event.key.toLowerCase() ||
            key.toLowerCase() === event.code.toLowerCase()
        );

        if (modifierMatch && keyMatch) {
          if (preventDefault) {
            event.preventDefault();
          }
          handler(event);
        }
      });
    },
    [shortcuts]
  );

  useEventListeners(
    [{ event: "keydown", handler: handleKeyDown }],
    dependencies
  );
};

/**
 * Hook for handling click outside element
 */
export const useClickOutside = (ref, handler, isActive = true) => {
  const handleClickOutside = useCallback(
    (event) => {
      if (ref.current && !ref.current.contains(event.target)) {
        handler(event);
      }
    },
    [ref, handler]
  );

  useEventListeners(
    isActive ? [{ event: "mousedown", handler: handleClickOutside }] : [],
    [isActive, handleClickOutside]
  );
};
