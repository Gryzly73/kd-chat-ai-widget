import React from "react";
import styled from "styled-components";
import SpeakerSvg from "../assets/icons/speaker-icon.svg";
import SpeakerMutedSvg from "../assets/icons/speaker-icon-muted.svg";

const SvgImg = styled.img`
  width: 18px;
  height: 18px;
  display: block;
  filter: ${(props) => {
    if (!props.$fillColor) return "none";

    // For light colors (white, cream, beige), invert to make them visible
    if (
      props.$fillColor === "#ffffff" ||
      props.$fillColor === "#fff5eb" ||
      props.$fillColor === "#e8d6c2"
    ) {
      return "invert(1)";
    }

    // For other colors, use brightness filter
    return "brightness(0) saturate(100%)";
  }};
`;

const SpeakerIcon = ({ muted = false, className, fillColor }) => {
  const svgSrc = muted ? SpeakerMutedSvg : SpeakerSvg;
  return (
    <SvgImg
      className={className}
      src={svgSrc}
      alt={muted ? "Speaker muted" : "Speaker"}
      $fillColor={fillColor}
      aria-hidden="true"
    />
  );
};

export default SpeakerIcon;
