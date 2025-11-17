import React from "react";
import styled from "styled-components";
import botAvatar from "../assets/ai_avatar/kd_ai_avatar_main.png";

const AvatarImg = styled.img`
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: inherit;
  display: block;
`;

const BotAvatarIcon = ({ className }) => (
  <AvatarImg className={className} src={botAvatar} alt="Bot Avatar" />
);

export default BotAvatarIcon;
