import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Compass } from "lucide-react";

export default function Footer() {
  return (
    <footer className="ocean-footer relative z-10">
      <div className="mx-auto max-w-[1480px] px-6 py-12 sm:px-10 lg:px-16">
        <div className="grid gap-12 border-b border-white/15 pb-10 md:grid-cols-[1.2fr_1fr_1fr]">
          <div>
            <div className="flex items-center gap-2.5 text-white">
              <Compass className="h-5 w-5 text-[#A7F1E8]" aria-hidden="true" />
              <span className="font-serif text-2xl font-semibold">
                OceanSearch<span className="text-[#A7F1E8]">.ai</span>
              </span>
            </div>
            <p className="mt-4 max-w-sm font-serif text-lg leading-relaxed text-white/75">
              A field guide to the life, light and landscapes beneath the surface.
            </p>
          </div>

          <div>
            <h3 className="footer-heading">
              Expedition
            </h3>
            <nav aria-label="Expedition pages" className="footer-links">
              <Link to="/photo-explorer">Photo Explorer</Link>
              <Link to="/video-explorer">Video Explorer</Link>
              <Link to="/encyclopedia">Marine Encyclopedia</Link>
              <Link to="/atlas">Ocean Atlas</Link>
              <Link to="/journal">Field Journal</Link>
              <Link to="/about">Models &amp; ethics</Link>
            </nav>
          </div>

          <div>
            <h3 className="footer-heading">Open ocean records</h3>
            <nav aria-label="Scientific sources" className="footer-links">
              <a href="https://www.marinespecies.org/" target="_blank" rel="noreferrer">
                WoRMS <ArrowUpRight aria-hidden="true" />
              </a>
              <a href="https://obis.org/" target="_blank" rel="noreferrer">
                OBIS <ArrowUpRight aria-hidden="true" />
              </a>
              <a
                href="https://huggingface.co/FathomNet/MBARI-315k-yolov8"
                target="_blank"
                rel="noreferrer"
              >
                MBARI / FathomNet <ArrowUpRight aria-hidden="true" />
              </a>
              <a href="https://www.fishbase.org/" target="_blank" rel="noreferrer">
                FishBase <ArrowUpRight aria-hidden="true" />
              </a>
            </nav>
          </div>
        </div>

        <div className="flex flex-col gap-3 pt-6 text-xs text-white/55 sm:flex-row sm:items-center sm:justify-between">
          <p>OceanSearch.ai · Built for curious minds and careful observation.</p>
          <p>Image credits are linked beside each photograph. Local-first by design.</p>
        </div>
      </div>
    </footer>
  );
}
