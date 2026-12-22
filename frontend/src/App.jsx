import React, { useEffect, useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import OceanBackdrop from "./components/OceanBackdrop";
import Navbar from "./components/Navbar";
import Footer from "./components/Footer";
import HomePage from "./pages/HomePage";
import PhotoExplorerPage from "./pages/PhotoExplorerPage";
import VideoExplorerPage from "./pages/VideoExplorerPage";
import EncyclopediaPage from "./pages/EncyclopediaPage";
import OceanAtlasPage from "./pages/OceanAtlasPage";
import JournalPage from "./pages/JournalPage";
import AboutPage from "./pages/AboutPage";
import { getHealth } from "./services/api";

export default function App() {
  const [healthStatus, setHealthStatus] = useState("connecting");

  useEffect(() => {
    getHealth()
      .then((h) => setHealthStatus(h?.status || "ok"))
      .catch(() => setHealthStatus("degraded"));
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <BrowserRouter>
        <div className="ocean-app relative flex min-h-screen flex-col bg-[#020B13] text-[#EAF4F5]">
          <OceanBackdrop />
          <Navbar healthStatus={healthStatus} />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/photo-explorer" element={<PhotoExplorerPage />} />
              <Route path="/video-explorer" element={<VideoExplorerPage />} />
              <Route path="/encyclopedia" element={<EncyclopediaPage />} />
              <Route path="/atlas" element={<OceanAtlasPage />} />
              <Route path="/journal" element={<JournalPage />} />
              <Route path="/about" element={<AboutPage />} />
            </Routes>
          </main>
          <Footer />
        </div>
      </BrowserRouter>
    </MotionConfig>
  );
}
