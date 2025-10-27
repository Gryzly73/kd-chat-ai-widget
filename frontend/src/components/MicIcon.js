import React from "react";
import styled from "styled-components";

// Helper function to convert hex color to CSS filter
const hexToFilter = (hex, theme) => {
  // For primary color, this filter approximates the color used elsewhere
  if (hex === theme.colors.primary) {
    return "invert(44%) sepia(29%) saturate(1019%) hue-rotate(359deg) brightness(89%) contrast(90%)";
  }
  return "none";
};

const MicImg = styled.img`
  width: 24px;
  height: 24px;
  filter: ${(props) =>
    hexToFilter(props.$fillColor || props.theme.colors.primary, props.theme)};
`;

import micSvg from "../assets/icons/mic-icon.svg";

const MicIcon = ({ className, fillColor }) => (
  <MicImg
    className={className}
    $fillColor={fillColor}
    src={micSvg}
    alt="Microphone"
  />
);

export default MicIcon;
