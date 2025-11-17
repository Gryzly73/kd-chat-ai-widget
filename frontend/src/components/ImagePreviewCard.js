import React from "react";
import styled from "styled-components";
import { hoverEffect } from "../styles/mixins";

// Presentational component for image preview with actions
// Props are intentionally minimal and the component is stateless
const Container = styled.div`
  display: flex;
  align-items: center;
  gap: ${(props) => props.theme.spacing.sm};
  padding: ${(props) => props.theme.spacing.sm};
  background: ${(props) => props.theme.colors.backgroundLight};
  border-radius: ${(props) => props.theme.borderRadius.md};
  margin-bottom: ${(props) => props.theme.spacing.sm};
`;

const Thumb = styled.img`
  width: 60px;
  height: 60px;
  object-fit: cover;
  border-radius: ${(props) => props.theme.borderRadius.sm};
  border: 1px solid ${(props) => props.theme.colors.border};
`;

const Info = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.xs};
`;

const Name = styled.div`
  font-size: ${(props) => props.theme.fontSizes.sm};
  color: ${(props) => props.theme.colors.text};
  font-weight: ${(props) => props.theme.fontWeights.medium};
`;

const Actions = styled.div`
  display: flex;
  gap: ${(props) => props.theme.spacing.xs};
`;

const ActionButton = styled.button`
  padding: ${(props) => props.theme.spacing.xs}
    ${(props) => props.theme.spacing.sm};
  border-radius: ${(props) => props.theme.borderRadius.sm};
  font-size: ${(props) => props.theme.fontSizes.xs};
  border: 1px solid ${(props) => props.theme.colors.border};
  cursor: pointer;
  transition: ${(props) => props.theme.transitions.button};
  ${hoverEffect}

  ${(props) =>
    props.$primary &&
    `
    background: ${props.theme.colors.primary};
    color: ${props.theme.colors.textLight};
    border-color: ${props.theme.colors.primary};
    &:hover { box-shadow: ${props.theme.shadows.sm}; }
  `}

  ${(props) =>
    !props.$primary &&
    `
    background: ${props.theme.colors.background};
    color: ${props.theme.colors.text};
    &:hover { box-shadow: ${props.theme.shadows.sm}; }
  `}

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const ImagePreviewCard = React.memo(
  ({
    imageSrc,
    fileName,
    isLoading = false,
    onSend = () => {},
    onCancel = () => {},
    sendLabel = "Отправить",
    cancelLabel = "Отмена",
    className,
  }) => {
    return (
      <Container className={className}>
        <Thumb src={imageSrc} alt={fileName || "preview"} />
        <Info>
          <Name>{fileName || "Изображение"}</Name>
          <Actions>
            <ActionButton $primary onClick={onSend} disabled={isLoading}>
              {isLoading ? "Загрузка изображения..." : sendLabel}
            </ActionButton>
            {!isLoading && (
              <ActionButton onClick={onCancel}>{cancelLabel}</ActionButton>
            )}
          </Actions>
        </Info>
      </Container>
    );
  }
);

ImagePreviewCard.displayName = "ImagePreviewCard";

export default ImagePreviewCard;
