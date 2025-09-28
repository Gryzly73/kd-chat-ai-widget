import React from "react";
import styled from "styled-components";
import messageIcon from "../assets/icons/message-icon.svg";

const MessageContainer = styled.div`
  width: 100%;
  height: 100%;

  & img {
    width: 100%;
    height: 100%;
    object-fit: contain;
  }

  /* Set CSS custom properties for the SVG */
  --message-fill: ${(props) =>
    props.$fillColor || props.theme.colors.brand.cream};
  --message-stroke: ${(props) =>
    props.$strokeColor || props.theme.colors.primary};
`;

const MessageIcon = ({ className, fillColor, strokeColor }) => (
  <MessageContainer
    className={className}
    $fillColor={fillColor}
    $strokeColor={strokeColor}
  >
    <img src={messageIcon} alt="Message Icon" />
  </MessageContainer>
);

export default MessageIcon;
