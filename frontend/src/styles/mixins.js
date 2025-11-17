import { css } from "styled-components";

// Circular button mixin
export const circularButton = css`
  border-radius: ${(props) => props.theme.borderRadius.round};
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: ${(props) => props.theme.transitions.transform};

  &:hover {
    transform: translateY(-2px);
  }

  &:active {
    transform: translateY(0);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none;
    box-shadow: none;
  }
`;

// Gradient background mixin
export const gradientBackground = (gradientKey = "primary") => css`
  background: ${(props) => props.theme.gradients[gradientKey]};
`;

// Focus styles mixin with enhanced accessibility
export const focusStyles = css`
  &:focus-visible {
    outline: 2px solid ${(props) => props.theme.colors.primary};
    outline-offset: 2px;
    box-shadow: 0 0 0 4px ${(props) => props.theme.colors.primary + "33"};
  }

  &:focus:not(:focus-visible) {
    outline: none;
  }

  /* High contrast mode support */
  @media (prefers-contrast: high) {
    &:focus-visible {
      outline: 3px solid;
      outline-offset: 2px;
    }
  }
`;

// Scroll styles mixin
export const customScrollbar = css`
  &::-webkit-scrollbar {
    width: 4px;
  }

  &::-webkit-scrollbar-track {
    background: transparent;
  }

  &::-webkit-scrollbar-thumb {
    background: ${(props) => props.theme.colors.borderDark};
    border-radius: ${(props) => props.theme.borderRadius.xs};
  }

  &::-webkit-scrollbar-thumb:hover {
    background: ${(props) => props.theme.colors.textMuted};
  }
`;

// Text overflow ellipsis mixin
export const textEllipsis = css`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`;

// Smooth animation for reduced motion preference
export const respectReducedMotion = css`
  @media (prefers-reduced-motion: reduce) {
    animation: none !important;
    transition: none !important;
  }
`;

// Avatar styles mixin
export const avatarBase = (size = "md") => css`
  width: ${(props) => props.theme.components.avatar.sizes[size].width};
  height: ${(props) => props.theme.components.avatar.sizes[size].height};
  border-radius: ${(props) => props.theme.borderRadius.round};
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: ${(props) => props.theme.components.avatar.sizes[size].fontSize};
  flex-shrink: 0;
  color: ${(props) => props.theme.colors.textLight};
`;

// Button size variations mixin
export const buttonSize = (size = "md") => css`
  width: ${(props) => props.theme.components.button.sizes[size].width};
  height: ${(props) => props.theme.components.button.sizes[size].height};
  font-size: ${(props) => props.theme.components.button.sizes[size].fontSize};
`;

// Message bubble base styles
export const messageBubbleBase = css`
  max-width: ${(props) => props.theme.components.chat.maxWidth};
  padding: ${(props) => props.theme.spacing.md}
    ${(props) => props.theme.spacing.lg};
  border-radius: ${(props) => props.theme.borderRadius.xl};
  line-height: ${(props) => props.theme.lineHeights.normal};
  word-break: break-word;
  overflow-wrap: anywhere;
  hyphens: auto;
  white-space: pre-wrap;
  min-width: ${(props) => props.theme.components.chat.minWidth};
  font-size: ${(props) => props.theme.fontSizes.md};
  transition: ${(props) => props.theme.transitions.button};
`;

// Card/Container shadow styles
export const cardShadow = css`
  box-shadow: ${(props) => props.theme.shadows.xl};
  border-radius: ${(props) => props.theme.borderRadius.lg};
  background: ${(props) => props.theme.colors.backgroundLight};
`;

// Flex center mixin
export const flexCenter = css`
  display: flex;
  align-items: center;
  justify-content: center;
`;

// Responsive container for mobile
export const responsiveContainer = css`
  @media (max-width: ${(props) => props.theme.breakpoints.mobile}) {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100% !important;
    height: 100% !important;
    border-radius: 0 !important;
  }
`;

// Input field base styles
export const inputBase = css`
  border: none;
  background: transparent;
  outline: none;
  font-family: inherit;
  font-size: ${(props) => props.theme.fontSizes.md};
  line-height: ${(props) => props.theme.lineHeights.normal};
  color: ${(props) => props.theme.colors.text};

  &::placeholder {
    color: ${(props) => props.theme.colors.textMuted};
  }
`;

// Hover effect for interactive elements
export const hoverEffect = css`
  transition: ${(props) => props.theme.transitions.button};

  &:hover {
    transform: scale(1.05);
  }

  &:active {
    transform: scale(0.95);
  }
`;

// Status indicator styles
export const statusIndicator = css`
  position: absolute;
  width: ${(props) => props.theme.spacing.lg};
  height: ${(props) => props.theme.spacing.lg};
  border-radius: ${(props) => props.theme.borderRadius.round};
  border: 2px solid ${(props) => props.theme.colors.backgroundLight};
  transition: ${(props) => props.theme.transitions.transform};
`;

// Loading animation base
export const loadingAnimation = css`
  animation-duration: ${(props) => props.theme.animations.durations.typing};
  animation-iteration-count: infinite;
  animation-timing-function: ${(props) =>
    props.theme.animations.easings.easeInOut};
`;

// Notification badge styles
export const notificationBadge = css`
  position: absolute;
  top: ${(props) => props.theme.spacing.sm};
  right: ${(props) => props.theme.spacing.sm};
  width: ${(props) => props.theme.spacing.md};
  height: ${(props) => props.theme.spacing.md};
  background: ${(props) => props.theme.colors.notification};
  border-radius: ${(props) => props.theme.borderRadius.round};
  border: 2px solid ${(props) => props.theme.colors.backgroundLight};
`;

// Code block styles
export const codeBlock = css`
  background: ${(props) => props.theme.colors.backgroundDark};
  color: ${(props) => props.theme.colors.textCode};
  padding: ${(props) => props.theme.spacing.sm};
  border-radius: ${(props) => props.theme.borderRadius.sm};
  overflow-x: auto;
  font-size: ${(props) => props.theme.fontSizes.sm};
  margin: ${(props) => props.theme.spacing.sm} 0;
  max-height: ${(props) => props.theme.components.chat.messageMaxHeight};
  ${customScrollbar}
`;

// Inline code styles
export const inlineCode = css`
  background: ${(props) => props.theme.colors.codeBg};
  padding: 2px ${(props) => props.theme.spacing.xs};
  border-radius: ${(props) => props.theme.borderRadius.xs};
  font-size: ${(props) => props.theme.fontSizes.sm};
`;

// Link styles
export const linkStyles = css`
  color: ${(props) => props.theme.colors.link};
  text-decoration: underline;

  &:hover {
    opacity: 0.8;
  }
`;

// Disabled state mixin
export const disabledState = css`
  opacity: 0.6;
  pointer-events: none;
  cursor: not-allowed;
`;

// High contrast support mixin
export const highContrastSupport = css`
  @media (prefers-contrast: high) {
    border: 2px solid;
    background: Canvas;
    color: CanvasText;

    &:hover {
      background: Highlight;
      color: HighlightText;
    }
  }
`;

// Reduced motion support for individual animations
export const respectReducedMotionForAnimation = (
  animationName,
  duration,
  easing = "ease"
) => css`
  animation: ${animationName} ${duration} ${easing};

  @media (prefers-reduced-motion: reduce) {
    animation: none;
  }
`;

// Screen reader only text (visually hidden but accessible)
export const srOnly = css`
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
`;

// Skip link styles for keyboard navigation
export const skipLink = css`
  ${srOnly}

  &:focus {
    position: absolute;
    top: 0;
    left: 0;
    z-index: ${(props) => props.theme.zIndex.tooltip};
    padding: ${(props) => props.theme.spacing.sm}
      ${(props) => props.theme.spacing.md};
    background: ${(props) => props.theme.colors.backgroundLight};
    color: ${(props) => props.theme.colors.text};
    text-decoration: none;
    border: 2px solid ${(props) => props.theme.colors.primary};
    border-radius: ${(props) => props.theme.borderRadius.xs};
    width: auto;
    height: auto;
    clip: auto;
  }
`;

// Interactive element base styles with accessibility
export const interactiveElement = css`
  ${focusStyles}
  cursor: pointer;
  user-select: none;

  /* Ensure minimum touch target size for mobile */
  min-height: 44px;
  min-width: 44px;

  @media (max-width: ${(props) => props.theme.breakpoints.mobile}) {
    min-height: 48px;
    min-width: 48px;
  }

  /* Improve contrast for users with visual impairments */
  @media (prefers-contrast: high) {
    border: 1px solid;
  }
`;
