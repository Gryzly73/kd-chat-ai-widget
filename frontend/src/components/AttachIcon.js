import React from "react";
import styled from "styled-components";

// Helper function to convert hex color to CSS filter (reuse same approach as MicIcon)
const hexToFilter = (hex, theme) => {
  if (hex === theme.colors.primary) {
    return "invert(44%) sepia(29%) saturate(1019%) hue-rotate(359deg) brightness(89%) contrast(90%)";
  }
  return "none";
};

const AttachImg = styled.img`
  width: 24px;
  height: 24px;
  filter: ${(props) =>
    hexToFilter(props.$fillColor || props.theme.colors.primary, props.theme)};
`;

import attachSvg from "../assets/icons/attach-icon.svg";

const AttachIcon = ({ className, fillColor, style }) => (
  <AttachImg
    className={className}
    $fillColor={fillColor}
    src={attachSvg}
    alt="Attach"
    style={style}
  />
);

export default AttachIcon;
