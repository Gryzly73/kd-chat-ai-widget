import React from "react";
import styled from "styled-components";
import { focusStyles } from "../styles/mixins";

const ButtonContainer = styled.div`
  display: flex;
  justify-content: center;
  padding: ${(props) => props.theme.spacing.md};
  margin-top: ${(props) => props.theme.spacing.sm};
`;

const SearchButton = styled.button`
  ${focusStyles}
  background: ${(props) => props.theme.colors.primary};
  color: ${(props) => props.theme.colors.textLight};
  border: none;
  border-radius: ${(props) => props.theme.borderRadius.md};
  padding: ${(props) => props.theme.spacing.md} ${(props) => props.theme.spacing.lg};
  font-size: ${(props) => props.theme.fontSizes.md};
  font-weight: ${(props) => props.theme.fontWeights.semibold};
  cursor: pointer;
  transition: ${(props) => props.theme.transitions.button};
  box-shadow: ${(props) => props.theme.shadows.sm};

  &:hover:not(:disabled) {
    background: ${(props) => props.theme.colors.primaryHover};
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

const SearchButtonComponent = ({ onClick, disabled = false, children = "Начать поиск по введенным параметрам" }) => {
  return (
    <ButtonContainer>
      <SearchButton onClick={onClick} disabled={disabled}>
        {children}
      </SearchButton>
    </ButtonContainer>
  );
};

export default SearchButtonComponent;

