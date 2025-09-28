import React, {
  useState,
  useRef,
  useEffect,
  useCallback,
  useMemo,
} from "react";
import styled from "styled-components";
import {
  circularButton,
  gradientBackground,
  focusStyles,
  inputBase,
  customScrollbar,
  hoverEffect,
  disabledState,
  buttonSize,
} from "../styles/mixins";
import ScrollToBottomButton from "./ScrollToBottomButton";

const InputContainer = styled.div`
  padding: ${(props) => props.theme.spacing.lg};
  border-top: 1px solid ${(props) => props.theme.colors.border};
  background: ${(props) => props.theme.colors.backgroundLight};
`;

const InputWrapper = styled.div`
  display: flex;
  position: relative;
  align-items: flex-end;
  gap: ${(props) => props.theme.spacing.sm};
  background: ${(props) => props.theme.colors.background};
  border-radius: ${(props) => props.theme.borderRadius.xxl};
  padding: ${(props) => props.theme.spacing.sm}
    ${(props) => props.theme.spacing.md};
  border: 2px solid transparent;
  transition: ${(props) => props.theme.transitions.focus};

  &:focus-within {
    border-color: ${(props) => props.theme.colors.primary};
  }

  ${(props) => props.$disabled && disabledState}
`;

const TextArea = styled.textarea`
  ${inputBase}
  flex: 1;
  resize: none;
  max-height: ${(props) => props.theme.components.chat.inputMaxHeight};
  min-height: ${(props) => props.theme.components.chat.inputMinHeight};
  padding: ${(props) => props.theme.spacing.xs} 0;
  ${customScrollbar}
`;

const SendButton = styled.button`
  ${circularButton}
  ${gradientBackground("primary")}
  ${buttonSize("md")}
  ${focusStyles}
  color: ${(props) => props.theme.colors.textLight};
  ${hoverEffect}

  &:hover {
    box-shadow: ${(props) => props.theme.shadows.sm};
  }
`;

const CharCounter = styled.div`
  position: absolute;
  bottom: ${(props) => props.theme.spacing.xs};
  right: 50px;
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.textMuted};

  ${(props) =>
    props.$isNearLimit &&
    `
    color: ${props.theme.colors.errorLight};
  `}
`;

// Use theme configuration for max length
// const MAX_LENGTH = 500;

const MessageInput = React.memo(({ onSendMessage, disabled = false }) => {
  const [message, setMessage] = useState("");
  const textAreaRef = useRef(null);
  const [showScrollBtn, setShowScrollBtn] = useState(false);

  const isMessagesAtBottom = () => {
    const messagesEl = document.querySelector('[role="log"]');
    if (!messagesEl) return true;
    return (
      messagesEl.scrollHeight -
        messagesEl.scrollTop -
        messagesEl.clientHeight <
      80
    );
  };

  useEffect(() => {
    const messagesEl = document.querySelector('[role="log"]');
    if (!messagesEl) return undefined;
    const onScroll = () => setShowScrollBtn(!isMessagesAtBottom());
    // initial state
    setShowScrollBtn(!isMessagesAtBottom());
    messagesEl.addEventListener("scroll", onScroll, { passive: true });
    return () => messagesEl.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (textAreaRef.current) {
      textAreaRef.current.style.height = "auto";
      textAreaRef.current.style.height =
        textAreaRef.current.scrollHeight + "px";
    }
  }, [message]);

  // Memoize handlers to prevent recreation on each render
  const handleSubmit = useCallback(
    (e) => {
      e.preventDefault();
      if (message.trim() && !disabled && message.length <= 500) {
        // TODO: use theme.components.input.maxLength
        onSendMessage(message.trim());
        setMessage("");

        // Reset textarea height
        if (textAreaRef.current) {
          textAreaRef.current.style.height = "auto";
        }
      }
    },
    [message, disabled, onSendMessage]
  );

  const handleKeyPress = useCallback(
    (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSubmit(e);
      }
    },
    [handleSubmit]
  );

  const handleInputChange = useCallback((e) => {
    const value = e.target.value;
    if (value.length <= 500) {
      // TODO: use theme.components.input.maxLength
      setMessage(value);
    }
  }, []);

  // Memoize computed values to prevent unnecessary recalculations
  const canSend = useMemo(
    () => message.trim() && !disabled && message.length <= 500, // TODO: use theme.components.input.maxLength,
    [message, disabled]
  );

  const isNearLimit = useMemo(
    () => message.length > 500 * 0.8, // TODO: use theme.components.input.maxLength * theme.components.input.warningThreshold,
    [message.length]
  );

  return (
    <InputContainer>
      <form onSubmit={handleSubmit}>
        <InputWrapper $disabled={disabled}>
          <TextArea
            ref={textAreaRef}
            value={message}
            onChange={handleInputChange}
            onKeyPress={handleKeyPress}
            placeholder={disabled ? "Подключение..." : "Напишите сообщение..."}
            disabled={disabled}
            rows="1"
          />

          {message.length > 0 && (
            <CharCounter $isNearLimit={isNearLimit}>
              {message.length}/500
            </CharCounter>
          )}

          <SendButton
            type="submit"
            disabled={!canSend}
            aria-label="Отправить сообщение"
          >
            ➤
          </SendButton>
          {showScrollBtn && (
            <ScrollToBottomButton
              aria-label="Прокрутить вниз"
              onClick={() => {
                const messagesEl = document.querySelector('[role="log"]');
                if (messagesEl) {
                  messagesEl.scrollTop = messagesEl.scrollHeight;
                }
                setShowScrollBtn(false);
              }}
            >
              ↓
            </ScrollToBottomButton>
          )}
        </InputWrapper>
      </form>
    </InputContainer>
  );
});

MessageInput.displayName = "MessageInput";

export default MessageInput;
