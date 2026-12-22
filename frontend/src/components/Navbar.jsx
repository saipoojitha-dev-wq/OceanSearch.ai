import React, { useState } from "react";
import { NavLink } from "react-router-dom";
import { Compass, Menu, X } from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Home" },
  { to: "/photo-explorer", label: "Photo" },
  { to: "/video-explorer", label: "Video" },
  { to: "/encyclopedia", label: "Encyclopedia" },
  { to: "/atlas", label: "Atlas" },
  { to: "/journal", label: "Journal" },
  { to: "/about", label: "About" },
];

export default function Navbar({ healthStatus }) {
  const [open, setOpen] = useState(false);

  return (
    <header className="ocean-nav sticky top-0 z-40">
      <div className="mx-auto flex max-w-[1480px] items-center justify-between gap-5 px-5 py-3 sm:px-8">
        <NavLink
          to="/"
          className="group flex shrink-0 items-center gap-2.5 text-white"
          onClick={() => setOpen(false)}
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-full border border-white/40 text-[#A7F1E8] transition group-hover:border-white">
            <Compass className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <span className="font-serif text-xl font-semibold tracking-wide text-white">
              OceanSearch<span className="text-[#A7F1E8]">.ai</span>
            </span>
            <p className="hidden text-[9px] uppercase tracking-[0.22em] text-white/65 sm:block">
              Explore the world beneath
            </p>
          </div>
        </NavLink>

        <nav aria-label="Main navigation" className="main-navigation hidden items-center gap-0.5 lg:flex">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `rounded-full px-2.5 py-2 text-[12px] font-medium transition xl:px-3 ${
                  isActive
                    ? "bg-white/20 text-white"
                    : "text-white/85 hover:bg-white/10 hover:text-white"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-3">
          <span
            className={`hidden h-2 w-2 rounded-full sm:block ${
              healthStatus === "ok"
                ? "bg-emerald-300"
                : healthStatus === "degraded"
                ? "bg-amber-300"
                : "bg-white/50"
            }`}
            role="status"
            aria-label={`Backend ${healthStatus}`}
            title={`Backend ${healthStatus}`}
          />
          <button
            type="button"
            className="nav-menu-button rounded-full border border-white/45 p-2 text-white lg:hidden"
            aria-label={open ? "Close navigation menu" : "Open navigation menu"}
            aria-expanded={open}
            onClick={() => setOpen((prev) => !prev)}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      {open && (
        <nav
          aria-label="Mobile navigation"
          className="nav-mobile-navigation border-t border-white/20 bg-[#06394D]/95 px-4 py-3 backdrop-blur-xl lg:hidden"
        >
          <div className="flex flex-col gap-1">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `rounded-lg px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? "bg-white/15 text-white"
                      : "text-white/85 hover:bg-white/10"
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </div>
        </nav>
      )}
    </header>
  );
}
