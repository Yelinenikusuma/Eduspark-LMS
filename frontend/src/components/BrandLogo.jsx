import React, { useState } from 'react';

/**
 * Displays the official user-supplied EduSpark logo (/eduspark-logo.png).
 * Per brand rules, never generates, alters, or replaces the logo artwork.
 */
export const BrandLogo = ({
  size = 'md',
  lightBg = true,
  showTagline = false,
  className = '',
}) => {
  const [missing, setMissing] = useState(false);

  const heights = {
    sm: 'h-9',
    md: 'h-12',
    lg: 'h-16',
    xl: 'h-20',
  };

  if (missing) {
    return (
      <div
        className={`inline-flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-3 py-1.5 text-center ${
          lightBg
            ? 'border-brand-navy/30 bg-white text-brand-navy'
            : 'border-white/40 bg-white/10 text-white'
        } ${className}`}
        title="Add your official eduspark-logo.png to frontend/public/"
      >
        <span className="text-xs font-bold tracking-wide uppercase">EduSpark</span>
        <span className="text-[10px] opacity-75">frontend/public/eduspark-logo.png</span>
      </div>
    );
  }

  return (
    <div className={`inline-flex flex-col items-center gap-1 ${className}`}>
      <div className="inline-flex items-center">
        <img
          src="/eduspark-logo.png"
          alt="EduSpark – Learn. Grow. Shine."
          onError={() => setMissing(true)}
          className={`${heights[size] || heights.md} w-auto object-contain select-none`}
        />
      </div>
      {showTagline && (
        <span
          className={`text-xs font-semibold tracking-wider uppercase ${
            lightBg ? 'text-brand-navy' : 'text-brand-amber'
          }`}
        >
          Learn. Grow. Shine.
        </span>
      )}
    </div>
  );
};

export default BrandLogo;
