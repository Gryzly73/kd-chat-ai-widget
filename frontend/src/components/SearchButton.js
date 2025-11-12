import React from "react";
import styled from "styled-components";
import { focusStyles } from "../styles/mixins";

const ButtonContainer = styled.div`
  display: flex;
  justify-content: ${(props) => props.justify || "center"};
  gap: ${(props) => props.gap || props.theme.spacing.sm};
  padding: ${(props) => props.padding || props.theme.spacing.sm};
  margin-top: ${(props) => props.marginTop || props.theme.spacing.sm};
  flex-wrap: wrap;
`;

const SearchButton = styled.button`
  ${focusStyles}
  background: ${(props) => props.variant === "secondary" ? props.theme.colors.backgroundLight : props.theme.colors.primary};
  color: ${(props) => props.variant === "secondary" ? props.theme.colors.text : props.theme.colors.textLight};
  border: ${(props) => props.variant === "secondary" ? `1px solid ${props.theme.colors.border}` : "none"};
  border-radius: ${(props) => props.theme.borderRadius.md};
  padding: ${(props) => props.small ? `${props.theme.spacing.xs} ${props.theme.spacing.sm}` : `${props.theme.spacing.md} ${props.theme.spacing.lg}`};
  font-size: ${(props) => props.small ? props.theme.fontSizes.sm : props.theme.fontSizes.md};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
  cursor: pointer;
  transition: ${(props) => props.theme.transitions.button};
  box-shadow: ${(props) => props.theme.shadows.sm};
  white-space: nowrap;

  &:hover:not(:disabled) {
    background: ${(props) => props.variant === "secondary" ? props.theme.colors.border : props.theme.colors.primaryHover};
    box-shadow: ${(props) => props.theme.shadows.md};
    transform: translateY(-1px);
  }

  &:active:not(:disabled) {
    transform: translateY(0);
    box-shadow: ${(props) => props.theme.shadows.sm};
  }

  &:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
`;

const SearchButtonComponent = ({ 
  onClick, 
  disabled = false, 
  children = "Начать поиск по введенным параметрам",
  variant = "primary",
  small = false,
  containerProps = {}
}) => {
  return (
    <ButtonContainer {...containerProps}>
      <SearchButton onClick={onClick} disabled={disabled} variant={variant} small={small}>
        {children}
      </SearchButton>
    </ButtonContainer>
  );
};

export default SearchButtonComponent;

