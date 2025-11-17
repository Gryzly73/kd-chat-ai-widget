import React from "react";
import styled from "styled-components";
import AttachIcon from "./AttachIcon";

const PreviewContainer = styled.div`
  display: flex;
  align-items: center;
  gap: ${(props) => props.theme.spacing.sm};
  padding: ${(props) => props.theme.spacing.sm};
  background: transparent;
  border-radius: ${(props) => props.theme.borderRadius.md};
  margin-bottom: ${(props) => props.theme.spacing.sm};
`;

const PreviewImage = styled.img`
  width: 48px;
  height: 48px;
  object-fit: cover;
  border-radius: ${(props) => props.theme.borderRadius.sm};
  border: 1px solid ${(props) => props.theme.colors.border};
`;

const FileInfo = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: ${(props) => props.theme.spacing.xs};
`;

const FileName = styled.div`
  font-size: ${(props) => props.theme.fontSizes.sm};
  color: ${(props) => props.theme.colors.text};
  font-weight: ${(props) => props.theme.fontWeights.medium};
`;

const FileStatus = styled.div`
  font-size: ${(props) => props.theme.fontSizes.sm};
  color: ${(props) => props.theme.colors.text};
  font-style: normal;
  margin-top: ${(props) => props.theme.spacing.xs};
`;

const MessageImagePreview = React.memo(({ fileName, imageSrc, className }) => {
  return (
    <>
      <PreviewContainer className={className}>
        <PreviewImage src={imageSrc} alt={fileName || "preview"} />
        <FileInfo>
          <FileName>{fileName || "Изображение"}</FileName>
        </FileInfo>
      </PreviewContainer>
      <FileStatus>
        <AttachIcon
          style={{
            verticalAlign: "middle",
            marginRight: "8px",
            width: "16px",
            height: "16px",
          }}
        />
        Изображение отправлено
      </FileStatus>
    </>
  );
});

MessageImagePreview.displayName = "MessageImagePreview";

export default MessageImagePreview;
