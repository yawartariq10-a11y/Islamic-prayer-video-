import React, {useEffect, useState} from 'react';
import {continueRender, delayRender} from 'remotion';
import '@fontsource/inter/500.css';
import '@fontsource/inter/600.css';
import '@fontsource/inter/700.css';
import '@fontsource/inter/800.css';
import '@fontsource/bebas-neue/400.css';
import '@fontsource/share-tech-mono/400.css';

/** Blocks rendering until the bundled (OFL) fonts are loaded, so no frame renders with a fallback face. */
export const FontGate: React.FC<{children: React.ReactNode}> = ({children}) => {
  const [handle] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all([
      ...['500', '600', '700', '800'].map((w) => document.fonts.load(`${w} 40px Inter`)),
      document.fonts.load('400 40px "Bebas Neue"'),
      document.fonts.load('400 40px "Share Tech Mono"'),
    ]).then(() => continueRender(handle));
  }, [handle]);
  return <>{children}</>;
};
