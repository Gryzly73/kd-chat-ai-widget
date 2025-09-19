import React from "react";
import styled from "styled-components";

const BackgroundDiv = styled.div`
  width: 100%;
  height: 100%;
  background-color: ${(props) => props.theme.colors.secondary};
  opacity: 0.4;
  mask: url("/media/icons/chat_background_icon.svg") no-repeat center/contain;
  -webkit-mask: url("/media/icons/chat_background_icon.svg") no-repeat
    center/contain;
`;

const ChatBackgroundIcon = ({ className }) => (
  <BackgroundDiv className={className} />
);

export default ChatBackgroundIcon;
