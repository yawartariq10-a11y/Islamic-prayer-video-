import type React from 'react';

/** Caption looks. Pick one with "style" in episode.json → captions. All fonts are SIL Open Font License. */
export const CAPTION_STYLES: Record<string, {label: string; size: number; css: React.CSSProperties; upper?: boolean}> = {
  montserrat: {label: 'Montserrat ExtraBold', size: 72, css: {fontFamily: '"Montserrat"', fontWeight: 800, letterSpacing: -0.5}},
  serif: {label: 'DM Serif Display', size: 86, css: {fontFamily: '"DM Serif Display"', fontWeight: 400, letterSpacing: 0}},
  outfit: {label: 'Outfit SemiBold', size: 80, css: {fontFamily: '"Outfit"', fontWeight: 600, letterSpacing: -0.5}},
  oswald: {label: 'Oswald Medium (caps)', size: 78, upper: true, css: {fontFamily: '"Oswald"', fontWeight: 500, letterSpacing: 1.5}},
};

/** Soft cinematic shadow instead of a hard outline: readable on light and dark areas. */
export const CAPTION_SHADOW = '0 2px 3px rgba(0,0,0,0.75), 0 4px 14px rgba(0,0,0,0.65), 0 0 36px rgba(2,3,12,0.75)';
