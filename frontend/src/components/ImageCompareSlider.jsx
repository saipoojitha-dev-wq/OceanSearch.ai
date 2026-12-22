import React, { useState } from "react";
import { Columns2, SlidersHorizontal } from "lucide-react";

/**
 * Interactive comparison viewer supporting both a draggable split slider
 * and side-by-side comparison for Original, Annotated, and Enhanced images.
 */
export default function ImageCompareSlider({
  leftSrc,
  leftLabel = "Original",
  rightSrc,
  rightLabel = "AI Annotated",
}) {
  const [mode, setMode] = useState("slider"); // "slider" | "side"
  const [split, setSplit] = useState(52);

  if (!leftSrc && !rightSrc) return null;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-xs text-[#EAF4F5]/75">
          <span className="rounded-full border border-[#0A3145] bg-[#020B13] px-2.5 py-1">
            Left: {leftLabel}
          </span>
          <span className="rounded-full border border-[#64D8E8]/35 bg-[#020B13] px-2.5 py-1 text-[#64D8E8]">
            Right: {rightLabel}
          </span>
        </div>
        <div className="flex items-center gap-1 rounded-full border border-[#0A3145] bg-[#020B13] p-1 text-xs">
          <button
            type="button"
            onClick={() => setMode("slider")}
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 transition ${
              mode === "slider"
                ? "bg-[#087E8B] text-[#EAF4F5]"
                : "text-[#EAF4F5]/70 hover:text-[#EAF4F5]"
            }`}
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Slider
          </button>
          <button
            type="button"
            onClick={() => setMode("side")}
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 transition ${
              mode === "side"
                ? "bg-[#087E8B] text-[#EAF4F5]"
                : "text-[#EAF4F5]/70 hover:text-[#EAF4F5]"
            }`}
          >
            <Columns2 className="h-3.5 w-3.5" />
            Side by Side
          </button>
        </div>
      </div>

      {mode === "slider" && leftSrc && rightSrc ? (
        <div className="relative overflow-hidden rounded-2xl border border-[#0A3145] bg-[#020B13]">
          <img
            src={rightSrc}
            alt={rightLabel}
            className="block max-h-[540px] w-full object-contain select-none"
          />
          <div
            className="absolute inset-0 overflow-hidden select-none"
            style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
          >
            <img
              src={leftSrc}
              alt={leftLabel}
              className="block h-full max-h-[540px] w-full object-contain"
            />
          </div>

          {/* Vertical divider line */}
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-y-0 w-0.5 bg-[#64D8E8] shadow-[0_0_12px_rgba(100,216,232,0.8)]"
            style={{ left: `${split}%` }}
          >
            <span className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border border-[#64D8E8] bg-[#020B13] px-2 py-1 text-[10px] font-mono text-[#64D8E8]">
              ↔
            </span>
          </div>

          <input
            type="range"
            min={0}
            max={100}
            value={split}
            aria-label="Compare original and processed image"
            onChange={(e) => setSplit(Number(e.target.value))}
            className="absolute inset-0 h-full w-full cursor-ew-resize opacity-0"
          />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {leftSrc && (
            <figure className="overflow-hidden rounded-2xl border border-[#0A3145] bg-[#020B13]">
              <figcaption className="border-b border-[#0A3145] px-3.5 py-2 text-xs font-medium text-[#EAF4F5]/80">
                {leftLabel}
              </figcaption>
              <img
                src={leftSrc}
                alt={leftLabel}
                className="max-h-[460px] w-full object-contain"
              />
            </figure>
          )}
          {rightSrc && (
            <figure className="overflow-hidden rounded-2xl border border-[#64D8E8]/30 bg-[#020B13]">
              <figcaption className="border-b border-[#0A3145] px-3.5 py-2 text-xs font-medium text-[#64D8E8]">
                {rightLabel}
              </figcaption>
              <img
                src={rightSrc}
                alt={rightLabel}
                className="max-h-[460px] w-full object-contain"
              />
            </figure>
          )}
        </div>
      )}
    </div>
  );
}
