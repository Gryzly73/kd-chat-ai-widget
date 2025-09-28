import React from "react";
import styled from "styled-components";

const BackgroundDiv = styled.div`
  width: 100%;
  height: 100%;
  background-color: ${(props) => props.theme.colors.secondary};
  opacity: 0.4;
  mask: url("${(props) => props.$maskUrl}") no-repeat center/contain;
  -webkit-mask: url("${(props) => props.$maskUrl}") no-repeat center/contain;
`;

import chatBackgroundIcon from "../assets/icons/chat_background_icon.svg";

const ChatBackgroundIcon = ({ className }) => (
  <BackgroundDiv className={className} $maskUrl={chatBackgroundIcon} />
);

export default ChatBackgroundIcon;
