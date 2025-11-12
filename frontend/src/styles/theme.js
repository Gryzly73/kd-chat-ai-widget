export const theme = {
  colors: {
    // Brand colors - КД фирменная палитра
    brand: {
      cream: "#fff5eb", // КД Кремовый
      beige: "#e8d6c2", // КД Бежевый
      sand: "#e8bf8c", // КД Песочный
      brown: "#91694a", // КД Коричневый
      vanilla: "#d6a38f", // КД Ванильный
      terracotta: "#ad6954", // КД Терракотовый
      gray: "#667882", // КД Сизый
      storm: "#3d4f57", // КД Грозовой
    },

    // Primary colors
    primary: "#91694a", // КД Коричневый
    primaryDark: "#3d4f57", // КД Грозовой
    secondary: "#e8bf8c", // КД Песочный
    secondaryDark: "#ad6954", // КД Терракотовый

    // Background colors
    background: "#fff5eb", // КД Кремовый
    backgroundLight: "#ffffff",
    backgroundDark: "#3d4f57", // КД Грозовой

    // Text colors
    text: "#3d4f57", // КД Грозовой
    textSecondary: "#667882", // КД Сизый
    textMuted: "#91694a", // КД Коричневый
    textLight: "#fff5eb", // КД Кремовый
    textCode: "#f8f8f2",

    // Status colors
    success: "#2ed573",
    warning: "#ffa502",
    error: "#ff4757",
    errorLight: "#ff6b6b",
    errorBg: "#ffebee",
    errorBorder: "#ffcdd2",
    errorText: "#c62828",

    // Border colors
    border: "#e1e8ed",
    borderLight: "#f0f0f0",
    borderDark: "#cccccc",

    // Special colors
    notification: "#ff4757",
    link: "#1e90ff",
    codeBg: "rgba(0, 0, 0, 0.1)",
    overlay: "rgba(255, 255, 255, 0.2)",
    overlayHover: "rgba(255, 255, 255, 0.3)",

    // Markdown colors
    markdownBg: "#e3f2fd",
    markdownBorder: "#2196f3",
    markdownText: "#1565c0",

    // High contrast mode support
    canvas: "Canvas",
    canvasText: "CanvasText",
    highlight: "Highlight",
    highlightText: "HighlightText",
  },

  gradients: {
    primary: "linear-gradient(135deg, #e8bf8c 0%, #91694a 100%)", // КД Песочный -> Коричневый
    secondary: "linear-gradient(135deg, #d6a38f 0%, #ad6954 100%)", // КД Ванильный -> Терракотовый
    error: "linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%)",
    errorAlt: "linear-gradient(135deg, #ff4757 0%, #c44569 100%)",
    disabled: "linear-gradient(135deg, #667882 0%, #3d4f57 100%)", // КД Сизый -> Грозовой
    user: "linear-gradient(135deg, #e8d6c2 0%, #667882 100%)", // КД Бежевый -> Сизый
    assistant: "linear-gradient(135deg, #e8bf8c 0%, #ad6954 100%)", // КД Песочный -> Терракотовый
    welcome: "linear-gradient(135deg, #fff5eb 0%, #e8d6c2 100%)", // КД Кремовый -> Бежевый
    warm: "linear-gradient(135deg, #d6a38f 0%, #91694a 100%)", // КД Ванильный -> Коричневый
    neutral: "linear-gradient(135deg, #e8d6c2 0%, #91694a 100%)", // КД Бежевый -> Коричневый
  },

  spacing: {
    xs: "4px",
    sm: "8px",
    md: "12px",
    lg: "16px",
    xl: "20px",
    xxl: "24px",
    xxxl: "32px",
    xxxxl: "40px",
  },

  borderRadius: {
    xs: "4px",
    sm: "8px",
    md: "12px",
    lg: "16px",
    xl: "18px",
    xxl: "20px",
    round: "50%",
  },

  shadows: {
    none: "none",
    xs: "0 1px 2px rgba(0, 0, 0, 0.05)",
    sm: "0 2px 8px rgba(102, 126, 234, 0.4)",
    md: "0 4px 12px rgba(102, 126, 234, 0.4)",
    lg: "0 8px 20px rgba(102, 126, 234, 0.6)",
    xl: "0 12px 36px rgba(0, 0, 0, 0.15)",
    chat: "0 12px 36px rgba(0, 0, 0, 0.15)",
    button: "0 4px 12px rgba(102, 126, 234, 0.4)",
    buttonHover: "0 8px 20px rgba(102, 126, 234, 0.6)",
  },

  fontSizes: {
    xs: "11px",
    sm: "12px",
    md: "14px",
    lg: "16px",
    xl: "18px",
    xxl: "20px",
    xxxl: "24px",
  },

  fontWeights: {
    normal: 400,
    medium: 500,
    semibold: 600,
    bold: 700,
  },

  lineHeights: {
    tight: 1.2,
    normal: 1.4,
    relaxed: 1.6,
  },

  transitions: {
    fast: "0.12s ease",
    normal: "0.2s ease",
    slow: "0.32s ease",
    transform:
      "transform 0.32s ease, opacity 0.32s ease, box-shadow 0.32s ease",
    button: "all 0.2s ease",
    focus: "border-color 0.2s ease",
  },

  zIndex: {
    base: 1,
    dropdown: 1000,
    sticky: 1020,
    fixed: 1030,
    modal: 1040,
    popover: 1050,
    tooltip: 1060,
    widget: 9999,
  },

  breakpoints: {
    mobile: "480px",
    tablet: "768px",
    desktop: "1024px",
    wide: "1200px",
  },

  // Component-specific configurations
  components: {
    button: {
      sizes: {
        sm: {
          width: "32px",
          height: "32px",
          fontSize: "14px",
        },
        md: {
          width: "36px",
          height: "36px",
          fontSize: "16px",
        },
        lg: {
          width: "60px",
          height: "60px",
          fontSize: "24px",
        },
      },
    },

    avatar: {
      sizes: {
        sm: {
          width: "24px",
          height: "24px",
          fontSize: "12px",
        },
        md: {
          width: "32px",
          height: "32px",
          fontSize: "16px",
        },
        lg: {
          width: "40px",
          height: "40px",
          fontSize: "18px",
        },
      },
    },

    chat: {
      maxWidth: "90%",
      minWidth: "120px",
      width: "380px", // Reduced from 420px
      height: "650px", // Increased by 30% (500px -> 650px) to accommodate search button
      minHeight: "250px", // Reduced from 300px
      maxHeight: "75vh", // Increased from 70vh to match height increase
      idealHeight: "70vh", // Increased from 65vh to match height increase
      headerHeight: "50px", // Reduced from 60px
      inputMaxHeight: "120px",
      inputMinHeight: "20px",
      messageMaxHeight: "450px", // Increased from 350px to match height increase
    },

    input: {
      maxLength: 500,
      warningThreshold: 0.8, // 80% of max length
    },
  },

  // Accessibility configurations
  accessibility: {
    // Minimum touch target sizes for mobile
    minTouchTarget: "44px",
    minTouchTargetMobile: "48px",

    // Focus ring specifications
    focusRingWidth: "2px",
    focusRingOffset: "2px",
    focusRingColor: "#667eea",
    focusRingColorAlpha: "rgba(102, 126, 234, 0.2)",

    // High contrast mode specifications
    highContrastBorderWidth: "2px",

    // Screen reader text
    srOnlyClip: "rect(0, 0, 0, 0)",
  },

  // Animation configurations
  animations: {
    durations: {
      fast: "0.15s",
      normal: "0.28s",
      slow: "0.3s",
      typing: "1.4s",
      pulse: "1.5s",
      bounce: "1s",
    },

    easings: {
      easeOut: "ease-out",
      easeInOut: "ease-in-out",
      cubicBezier: "cubic-bezier(0.4, 0, 0.2, 1)",
    },
  },
};
