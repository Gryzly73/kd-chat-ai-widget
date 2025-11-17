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
import { getApiUrl } from "../config/config";
import MicIcon from "./MicIcon";
import AttachIcon from "./AttachIcon";
import ImagePreviewCard from "./ImagePreviewCard";
import { useTheme } from "styled-components";

const InputContainer = styled.div`
  padding: ${(props) => props.theme.spacing.lg};
  border-top: 1px solid ${(props) => props.theme.colors.border};
  background: ${(props) => props.theme.colors.backgroundLight};
`;

const InputWrapper = styled.div`
  display: flex;
  position: relative;
  align-items: center;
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
  padding: ${(props) => props.theme.spacing.md} 0;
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

const MicButton = styled.button`
  ${circularButton}
  ${buttonSize("sm")}
  ${focusStyles}
  background: ${(props) =>
    props.$isRecording
      ? props.theme.colors.error
      : props.theme.colors.background};
  color: ${(props) =>
    props.$isRecording
      ? props.theme.colors.textLight
      : props.theme.colors.text};
  ${hoverEffect}
  transition: all 0.2s ease;

  &:hover {
    background: ${(props) =>
      props.$isRecording
        ? props.theme.colors.error
        : props.theme.colors.background};

    border: 2px solid ${(props) => props.theme.colors.brand.beige};
    box-shadow: ${(props) => props.theme.shadows.sm};
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const CharCounter = styled.div`
  position: absolute;
  /* place the counter inside the input wrapper: above the bottom edge but within the rounded container */
  bottom: ${(props) => props.theme.spacing.xs};
  left: ${(props) => props.theme.spacing.md};
  font-size: ${(props) => props.theme.fontSizes.xs};
  color: ${(props) => props.theme.colors.textMuted};
  background: transparent;
  padding: 0 ${(props) => props.theme.spacing.xs};

  ${(props) =>
    props.$isNearLimit &&
    `
    color: ${props.theme.colors.errorLight};
  `}
`;

const AttachButton = styled.button`
  ${circularButton}
  ${buttonSize("md")}
  ${focusStyles}
  background: ${(props) => props.theme.colors.background};
  color: ${(props) => props.theme.colors.text};
  ${hoverEffect}
  transition: all 0.2s ease;

  &:hover {
    background: ${(props) => props.theme.colors.background};
    border: 2px solid ${(props) => props.theme.colors.brand.beige};
    box-shadow: ${(props) => props.theme.shadows.sm};
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const ButtonsGroup = styled.div`
  display: flex;
  align-items: center;
  gap: 0;
`;

const HiddenFileInput = styled.input`
  display: none;
`;

// Use theme configuration for max length
// const MAX_LENGTH = 500;

const MessageInput = React.memo(
  ({
    onSendMessage,
    onLocalMessage,
    disabled = false,
    sessionId = null,
    onStartTyping = null,
  }) => {
    const [message, setMessage] = useState("");
    const textAreaRef = useRef(null);
    const [showScrollBtn, setShowScrollBtn] = useState(false);

    // Audio recording states
    const [isRecording, setIsRecording] = useState(false);
    const [isTranscribing, setIsTranscribing] = useState(false);
    const mediaRecorderRef = useRef(null);
    const audioChunksRef = useRef([]);

    // Image upload states
    const [selectedImage, setSelectedImage] = useState(null);
    const [imagePreview, setImagePreview] = useState(null);
    const [isAnalyzingImage, setIsAnalyzingImage] = useState(false);
    const fileInputRef = useRef(null);
    const imageDataUrlRef = useRef(null);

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

    // Cleanup effect for audio recording: stop recorder only if it is still recording
    useEffect(() => {
      return () => {
        try {
          const recorder = mediaRecorderRef.current;
          if (recorder && recorder.state === "recording") {
            recorder.stop();
          }
        } catch (err) {
          // Best-effort cleanup; don't throw from cleanup
          // eslint-disable-next-line no-console
          console.warn("Error during media recorder cleanup:", err);
        }
      };
    }, []);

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

    // Audio recording functions
    const startRecording = useCallback(async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: true,
        });
        const mediaRecorder = new MediaRecorder(stream);
        mediaRecorderRef.current = mediaRecorder;
        audioChunksRef.current = [];

        mediaRecorder.ondataavailable = (event) => {
          if (event.data.size > 0) {
            audioChunksRef.current.push(event.data);
          }
        };

        mediaRecorder.onstop = async () => {
          const audioBlob = new Blob(audioChunksRef.current, {
            type: "audio/wav",
          });
          await transcribeAudio(audioBlob);

          // Stop all tracks to release microphone
          stream.getTracks().forEach((track) => track.stop());
        };

        mediaRecorder.start();
        setIsRecording(true);
      } catch (error) {
        console.error("Error starting recording:", error);
        alert("Не удалось получить доступ к микрофону");
      }
    }, []);

    const stopRecording = useCallback(() => {
      if (mediaRecorderRef.current && isRecording) {
        mediaRecorderRef.current.stop();
        setIsRecording(false);
      }
    }, [isRecording]);

    const transcribeAudio = useCallback(async (audioBlob) => {
      setIsTranscribing(true);
      try {
        const formData = new FormData();
        formData.append("audio", audioBlob, "recording.wav");

        const transcribeUrl = getApiUrl("/transcribe");
        const response = await fetch(transcribeUrl, {
          method: "POST",
          body: formData,
        });

        if (response.ok) {
          const result = await response.json();
          const transcribedText = result.text || "";

          // Add transcribed text to current message
          setMessage((prev) => {
            const newText = prev
              ? `${prev} ${transcribedText}`
              : transcribedText;
            return newText.length <= 500 ? newText : prev; // Respect character limit
          });
        } else {
          console.error("Transcription failed:", response.statusText);
          alert("Ошибка при распознавании речи");
        }
      } catch (error) {
        console.error("Error transcribing audio:", error);
        alert("Ошибка при отправке аудио на сервер");
      } finally {
        setIsTranscribing(false);
      }
    }, []);

    const handleMicClick = useCallback(() => {
      if (isRecording) {
        stopRecording();
      } else {
        startRecording();
      }
    }, [isRecording, startRecording, stopRecording]);

    // Image upload functions
    const handleImageSelect = useCallback((event) => {
      const file = event.target.files[0];
      if (!file) return;

      // Validate file type
      const allowedTypes = [
        "image/jpeg",
        "image/jpg",
        "image/png",
        "image/gif",
        "image/bmp",
        "image/webp",
      ];
      if (!allowedTypes.includes(file.type)) {
        alert("Поддерживаются только изображения (JPG, PNG, GIF, BMP, WebP)");
        return;
      }

      // Validate file size (10MB max)
      const maxSize = 10 * 1024 * 1024; // 10MB
      if (file.size > maxSize) {
        alert("Размер файла не должен превышать 10MB");
        return;
      }

      setSelectedImage(file);

      // Create preview
      const reader = new FileReader();
      reader.onload = (e) => {
        setImagePreview(e.target.result);
      };
      reader.readAsDataURL(file);
    }, []);

    const handleImageUpload = useCallback(async () => {
      if (!selectedImage) return;

      // Create image data URL for preview (reuse existing if available)
      if (!imageDataUrlRef.current) {
        imageDataUrlRef.current = URL.createObjectURL(selectedImage);
      }

      // First, add a local user message indicating file was sent to avoid triggering AI twice
      try {
        if (onLocalMessage) {
          onLocalMessage(`Отправлен файл ${selectedImage.name}`, {
            imageData: imageDataUrlRef.current,
          });
        } else {
          onSendMessage(`Отправлен файл ${selectedImage.name}`);
        }
      } catch (err) {
        console.warn("Failed to send user file message", err);
      }

      // Start typing indicator for image analysis
      if (onStartTyping) {
        onStartTyping();
      }

      setIsAnalyzingImage(true);
      try {
        const formData = new FormData();
        formData.append("image", selectedImage);
        formData.append(
          "prompt",
          "Объясните, что изображено на фотографии, перечислите все предметы и опишите все детали."
        );
        if (sessionId) formData.append("session_id", sessionId);

        // const analyzeUrl = getApiUrl("/image/analyze");
        const analyzeUrl = getApiUrl("/image/product-search");
        const response = await fetch(analyzeUrl, {
          method: "POST",
          body: formData,
        });

        if (response.ok) {
          // Backend will push assistant response via WebSocket; just clear selection
          clearImageSelection();
        } else {
          console.error("Image analysis failed:", response.statusText);
          alert("Ошибка при анализе изображения");
        }
      } catch (error) {
        console.error("Error analyzing image:", error);
        alert("Ошибка при отправке изображения на сервер");
      } finally {
        setIsAnalyzingImage(false);
      }
    }, [selectedImage, onSendMessage, onLocalMessage, onStartTyping]);

    const clearImageSelection = useCallback(() => {
      // Clean up URL object to prevent memory leaks
      if (imageDataUrlRef.current) {
        URL.revokeObjectURL(imageDataUrlRef.current);
        imageDataUrlRef.current = null;
      }

      setSelectedImage(null);
      setImagePreview(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }, []);

    const handleAttachClick = useCallback(() => {
      if (fileInputRef.current) {
        fileInputRef.current.click();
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
        {/* Image preview section */}
        {selectedImage && imagePreview && (
          <ImagePreviewCard
            imageSrc={imagePreview}
            fileName={selectedImage.name}
            isLoading={isAnalyzingImage}
            onSend={handleImageUpload}
            onCancel={clearImageSelection}
          />
        )}

        <form onSubmit={handleSubmit}>
          <InputWrapper $disabled={disabled}>
            <TextArea
              ref={textAreaRef}
              value={message}
              onChange={handleInputChange}
              onKeyPress={handleKeyPress}
              placeholder={
                disabled ? "Подключение..." : "Напишите сообщение..."
              }
              disabled={disabled}
              rows="1"
            />

            {message.length > 0 && (
              <CharCounter $isNearLimit={isNearLimit}>
                {message.length}/500
              </CharCounter>
            )}

            <ButtonsGroup>
              <AttachButton
                type="button"
                onClick={handleAttachClick}
                disabled={disabled || isAnalyzingImage}
                aria-label="Прикрепить изображение"
              >
                <AttachIcon fillColor={useTheme().colors.primary} />
              </AttachButton>

              <MicButton
                type="button"
                onClick={handleMicClick}
                disabled={disabled || isTranscribing}
                $isRecording={isRecording}
                aria-label={
                  isRecording ? "Остановить запись" : "Начать запись"
                }
              >
                {isTranscribing ? (
                  "⏳"
                ) : isRecording ? (
                  "⏹"
                ) : (
                  <MicIcon fillColor={useTheme().colors.primary} />
                )}
              </MicButton>
            </ButtonsGroup>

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

          {/* Hidden file input */}
          <HiddenFileInput
            ref={fileInputRef}
            type="file"
            accept="image/*"
            onChange={handleImageSelect}
          />
        </form>
      </InputContainer>
    );
  }
);

MessageInput.displayName = "MessageInput";

export default MessageInput;
