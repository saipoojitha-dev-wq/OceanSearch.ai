import React from "react";

const MOTES = [
  { top: "14%", left: "12%", size: 3, delay: "0s" },
  { top: "28%", left: "34%", size: 2, delay: "2.5s" },
  { top: "19%", left: "68%", size: 4, delay: "1.2s" },
  { top: "45%", left: "84%", size: 2, delay: "4.1s" },
  { top: "62%", left: "22%", size: 3, delay: "3.2s" },
  { top: "74%", left: "58%", size: 2, delay: "5.4s" },
  { top: "38%", left: "51%", size: 2.5, delay: "6.0s" },
  { top: "82%", left: "15%", size: 3, delay: "1.8s" },
];

export default function OceanBackdrop() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden bg-[#020B13]"
    >
      <div className="ocean-light-rays absolute inset-0" />
      <div className="ocean-ray-beam absolute -top-24 left-[12%] h-[65vh] w-[22vw] rounded-full" />
      <div
        className="ocean-ray-beam absolute -top-20 left-[48%] h-[72vh] w-[18vw] rounded-full"
        style={{ animationDelay: "3.5s" }}
      />
      <div
        className="ocean-ray-beam absolute -top-24 right-[8%] h-[60vh] w-[20vw] rounded-full"
        style={{ animationDelay: "6s" }}
      />
      {MOTES.map((m, idx) => (
        <span
          key={idx}
          className="marine-snow-mote absolute rounded-full bg-[#64D8E8]/40"
          style={{
            top: m.top,
            left: m.left,
            width: `${m.size}px`,
            height: `${m.size}px`,
            animationDelay: m.delay,
            boxShadow: "0 0 8px rgba(100, 216, 232, 0.35)",
          }}
        />
      ))}
    </div>
  );
}
