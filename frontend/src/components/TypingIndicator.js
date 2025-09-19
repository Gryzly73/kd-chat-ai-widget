import React from "react";
import styled, { keyframes } from "styled-components";
import { respectReducedMotion } from "../styles/mixins";

// Typing dots
const bounce = keyframes`
  0%, 60%, 100% { 
    transform: scale(0.4);
    opacity: 0.4;
  }
  30% { 
    transform: scale(0.8);
    opacity: 0.8;
  }
`;

const DotsWrapper = styled.div`
  display: flex;
  align-items: center;
  gap: ${(props) => props.theme.spacing.xs - 1}px; // 3px
  height: ${(props) => props.theme.spacing.lg};
  ${respectReducedMotion}
`;

const Dot = styled.div`
  width: ${(props) => props.theme.spacing.sm}; // 5px
  height: ${(props) => props.theme.spacing.sm}; // 5px
  background: ${(props) => props.theme.colors.primary};
  border-radius: ${(props) => props.theme.borderRadius.round};
  animation: ${bounce} ${(props) => props.theme.animations.durations.typing}
    infinite ${(props) => props.theme.animations.easings.easeInOut};
  animation-delay: ${(props) => props.$delay};
  ${respectReducedMotion}
`;

const TypingIndicator = () => {
  return (
    <DotsWrapper>
      <Dot $delay="0s" />
      <Dot $delay="0.2s" />
      <Dot $delay="0.4s" />
    </DotsWrapper>
  );
};

export default TypingIndicator;
