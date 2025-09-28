import React from "react";
import styled from "styled-components";
import { focusStyles } from "../styles/mixins";

const Button = styled.button`
  ${focusStyles}
  position: absolute;
  right: ${(props) => props.theme.spacing.md};
  /* place the button above the input wrapper */
  bottom: calc(100% + ${(props) => props.theme.spacing.sm});
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: ${(props) => props.theme.colors.brand.beige};
  opacity: 0.6;
  color: ${(props) => props.theme.colors.primary};
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: ${(props) => props.theme.shadows.sd};
  cursor: pointer;
  z-index: ${(props) => props.theme.zIndex.fixed};
`;

export default function ScrollToBottomButton({
  onClick,
  children = "↓",
  ariaLabel = "Прокрутить вниз",
  title = "Прокрутить вниз",
  ...rest
}) {
  return (
    <Button onClick={onClick} aria-label={ariaLabel} {...rest}>
      {children}
    </Button>
  );
}
