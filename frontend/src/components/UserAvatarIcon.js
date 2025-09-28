import React from "react";
import styled from "styled-components";

// Helper function to convert hex color to CSS filter
const hexToFilter = (hex, theme) => {
  // For primary color, this filter approximates the color
  if (hex === theme.colors.primary) {
    return "invert(44%) sepia(29%) saturate(1019%) hue-rotate(359deg) brightness(89%) contrast(90%)";
  }
  return "none";
};

const AvatarImg = styled.img`
  width: 100%;
  height: 100%;
  filter: ${(props) =>
    hexToFilter(props.$fillColor || props.theme.colors.primary, props.theme)};
`;

import userAvatar from "../assets/icons/user-avatar.svg";

const UserAvatarIcon = ({ className, fillColor }) => (
  <AvatarImg
    className={className}
    $fillColor={fillColor}
    src={userAvatar}
    alt="User Avatar"
  />
);

export default UserAvatarIcon;
