import React, { useState } from "react";

/**
 * Renders appropriately licensed external underwater photography with graceful
 * abyssal CSS fallback when offline or unreachable, preserving source attribution.
 */
export default function MarinePhoto({
  src,
  alt,
  attribution,
  attributionUrl,
  className = "",
  aspectClass = "aspect-[16/10]",
  loading = "lazy",
  fetchPriority,
  children,
}) {
  const [failed, setFailed] = useState(false);

  return (
    <figure className={`relative overflow-hidden bg-[#061826] ${aspectClass} ${className}`}>
      {!failed && src ? (
        <img
          src={src}
          alt={alt}
          loading={loading}
          fetchpriority={fetchPriority}
          decoding="async"
          onError={() => setFailed(true)}
          className="h-full w-full object-cover transition duration-700"
        />
      ) : (
        <div
          aria-label={alt}
          className="relative flex h-full w-full items-center justify-center overflow-hidden bg-[radial-gradient(ellipse_at_30%_25%,rgba(100,216,232,0.22),transparent_55%),radial-gradient(ellipse_at_75%_75%,rgba(8,126,139,0.28),transparent_60%),linear-gradient(160deg,#0A3145_0%,#061826_55%,#020B13_100%)]"
        >
          <div className="absolute inset-0 opacity-20 bg-[radial-gradient(circle_at_50%_40%,#64D8E8_1px,transparent_1px)] [background-size:28px_28px]" />
          <span className="relative px-6 text-center font-serif text-lg italic text-[#EAF4F5]/75">
            {alt}
          </span>
        </div>
      )}

      {children}

      {attribution && (
        <figcaption className="absolute bottom-2.5 right-3 z-10 rounded-full bg-[#020B13]/75 px-2.5 py-1 text-[11px] text-[#EAF4F5]/80 backdrop-blur-sm">
          {attributionUrl ? (
            <a
              href={attributionUrl}
              target="_blank"
              rel="noreferrer"
              className="hover:text-[#64D8E8] underline decoration-[#64D8E8]/40"
            >
              {attribution}
            </a>
          ) : (
            attribution
          )}
        </figcaption>
      )}
    </figure>
  );
}
