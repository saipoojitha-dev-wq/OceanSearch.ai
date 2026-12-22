import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Clock,
  Film,
  Globe2,
  Loader2,
  NotebookPen,
  Play,
  RefreshCw,
  Square,
  Trash2,
  UploadCloud,
} from "lucide-react";
import EditorialMasthead from "../components/EditorialMasthead";
import MarineAssistantPanel from "../components/MarineAssistantPanel";
import {
  analyzeVideo,
  cancelVideoJob,
  createJournalEntry,
  getVideoJob,
  resolveMediaUrl,
} from "../services/api";

const MAX_VIDEO_MB = 100;

export default function VideoExplorerPage() {
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);

  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [videoMeta, setVideoMeta] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  const [modelId, setModelId] = useState("automatic_marine_discovery");
  const [confidence, setConfidence] = useState(0.25);
  const [sampleInterval, setSampleInterval] = useState(1.0);
  const [durationLimit, setDurationLimit] = useState(120);

  const [job, setJob] = useState(null);
  const [videoSourceMode, setVideoSourceMode] = useState("original"); // "original" | "annotated"
  const [error, setError] = useState(null);

  // Save to Journal modal
  const [journalOpen, setJournalOpen] = useState(false);
  const [journalTitle, setJournalTitle] = useState("");
  const [journalNotes, setJournalNotes] = useState("");
  const [obsLocation, setObsLocation] = useState("");
  const [obsDepth, setObsDepth] = useState("");
  const [waterTemp, setWaterTemp] = useState("");
  const [savingJournal, setSavingJournal] = useState(false);
  const [savedJournalId, setSavedJournalId] = useState(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  // Poll running video job
  useEffect(() => {
    if (!job || !["queued", "processing"].includes(job.status)) return undefined;
    const timer = setInterval(async () => {
      try {
        const updated = await getVideoJob(job.job_id);
        setJob(updated);
        if (updated.status === "completed" && updated.result) {
          setJournalTitle(
            `Underwater Video Dive — ${
              updated.result.categories?.[0]?.common_name ||
              updated.result.categories?.[0]?.raw_label ||
              "Observation"
            }`
          );
          if (updated.result.annotated_video_url) {
            setVideoSourceMode("annotated");
          }
        }
      } catch (err) {
        setError(err.message);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [job]);

  function handleSelectVideo(candidate) {
    if (!candidate) return;
    setError(null);
    setJob(null);
    setSavedJournalId(null);

    const extOk = /\.(mp4|mov|avi|webm|mkv)$/i.test(candidate.name || "");
    if (!extOk) {
      setError("Please select an MP4 (or locally supported MOV/AVI/WEBM) video file.");
      return;
    }
    if (candidate.size > MAX_VIDEO_MB * 1024 * 1024) {
      setError(`Video exceeds ${MAX_VIDEO_MB} MB upload limit.`);
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(candidate);
    setVideoMeta(null);
    setPreviewUrl(URL.createObjectURL(candidate));
  }

  function clearVideo() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setVideoMeta(null);
    setJob(null);
    setError(null);
    setSavedJournalId(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleStartAnalysis() {
    if (!file) {
      setError("Please select an underwater video first.");
      return;
    }
    setError(null);
    setSavedJournalId(null);
    try {
      const started = await analyzeVideo({
        file,
        modelId,
        confidenceThreshold: confidence,
        sampleIntervalSec: sampleInterval,
        maxDurationOverride: durationLimit,
      });
      setJob(started);
      setVideoSourceMode("original");
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCancelJob() {
    if (!job) return;
    try {
      const updated = await cancelVideoJob(job.job_id);
      setJob(updated);
    } catch (err) {
      setError(err.message);
    }
  }

  function seekToTimestamp(sec) {
    if (!videoRef.current) return;
    videoRef.current.currentTime = sec;
    videoRef.current.play().catch(() => {});
  }

  async function handleSaveJournal(e) {
    e.preventDefault();
    if (!job?.result) return;
    setSavingJournal(true);
    setError(null);
    try {
      const created = await createJournalEntry({
        title: journalTitle.trim() || "Underwater Video Dive Observation",
        analysis_id: job.result.analysis_id,
        entry_type: "video",
        personal_notes: journalNotes.trim(),
        observation_location: obsLocation.trim() || null,
        observation_depth_m: obsDepth !== "" ? Number(obsDepth) : null,
        water_temp_c: waterTemp !== "" ? Number(waterTemp) : null,
      });
      setSavedJournalId(created.id);
      setJournalOpen(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingJournal(false);
    }
  }

  const result = job?.result || null;
  const activeVideoSrc =
    result && videoSourceMode === "annotated" && result.annotated_video_url
      ? resolveMediaUrl(result.annotated_video_url)
      : result
      ? resolveMediaUrl(result.original_video_url)
      : previewUrl;

  const isRunning = job && ["queued", "processing"].includes(job.status);

  return (
    <div className="expedition-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <EditorialMasthead
        eyebrow="A moving world, frame by frame"
        title="Video Explorer"
        description="Follow an encounter through time, from the first frame to the last."
        image="https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c1/Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm/1920px-Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm.jpg"
        alt="A Crossota jellyfish seen during NOAA's deep-water Mariana expedition"
        attribution="NOAA Office of Ocean Exploration · Public domain"
        attributionUrl="https://commons.wikimedia.org/wiki/File:Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm"
      />

      {error && (
        <div
          role="alert"
          className="mt-6 flex items-start gap-3 rounded-xl border border-rose-400/40 bg-rose-950/40 p-4 text-sm text-rose-100"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" />
          <span>{error}</span>
        </div>
      )}

      {savedJournalId && (
        <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-400/40 bg-emerald-950/40 p-4 text-sm text-emerald-100">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-emerald-300" />
            <span>Video dive log archived to Digital Marine Field Journal.</span>
          </div>
          <Link
            to={`/journal?entry=${savedJournalId}`}
            className="rounded-full bg-emerald-500/20 px-4 py-1.5 text-xs font-semibold text-emerald-200"
          >
            Open in Field Journal →
          </Link>
        </div>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left: Upload & CPU Tracking Config */}
        <section className="space-y-6 lg:col-span-5">
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              handleSelectVideo(e.dataTransfer.files?.[0]);
            }}
            className={`rounded-2xl border-2 border-dashed p-6 transition ${
              dragActive
                ? "border-[#64D8E8] bg-[#0A3145]/50"
                : "border-[#0A3145] bg-[#061826]/65 hover:border-[#087E8B]"
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".mp4,.mov,.avi,.webm,.mkv,video/mp4,video/webm"
              className="sr-only"
              id="video-upload-input"
              onChange={(e) => handleSelectVideo(e.target.files?.[0])}
            />

            {!previewUrl ? (
              <label
                htmlFor="video-upload-input"
                className="flex cursor-pointer flex-col items-center py-8 text-center"
              >
                <span className="flex h-14 w-14 items-center justify-center rounded-full border border-[#64D8E8]/35 bg-[#020B13] text-[#64D8E8]">
                  <UploadCloud className="h-7 w-7" />
                </span>
                <span className="mt-4 font-serif text-xl font-semibold text-[#EAF4F5]">
                  Drop underwater video clip here
                </span>
                <span className="mt-1.5 text-xs text-[#EAF4F5]/65">
                  MP4 recommended (MOV/AVI/WEBM if locally supported) · ≤ {MAX_VIDEO_MB} MB
                </span>
              </label>
            ) : (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#EAF4F5]/80">
                  <span className="truncate font-mono">{file?.name}</span>
                  <div className="flex gap-2">
                    <label
                      htmlFor="video-upload-input"
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-[#0A3145] bg-[#020B13] px-3 py-1 hover:border-[#64D8E8]"
                    >
                      <RefreshCw className="h-3 w-3" />
                      Replace
                    </label>
                    <button
                      type="button"
                      onClick={clearVideo}
                      className="inline-flex items-center gap-1 rounded-full border border-rose-500/30 bg-rose-950/30 px-3 py-1 text-rose-200"
                    >
                      <Trash2 className="h-3 w-3" />
                      Remove
                    </button>
                  </div>
                </div>
                {videoMeta && (
                  <p className="font-mono text-xs text-[#64D8E8]">
                    Duration: {videoMeta.duration.toFixed(1)}s · Resolution:{" "}
                    {videoMeta.width}×{videoMeta.height}
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Tracking Configuration */}
          <div className="space-y-4 rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-6 text-xs">
            <div>
              <label className="block font-semibold uppercase tracking-wider text-[#64D8E8]">
                Detection &amp; Tracking Model
              </label>
              <select
                value={modelId}
                onChange={(e) => setModelId(e.target.value)}
                disabled={Boolean(isRunning)}
                className="mt-2 w-full rounded-xl border border-[#0A3145] bg-[#020B13] px-3 py-2.5 text-sm text-[#EAF4F5]"
              >
                <option value="automatic_marine_discovery">
                  Automatic Marine Discovery (YOLO-World)
                </option>
                <option value="general_marine_animals">
                  General Marine Animals (YOLO-World)
                </option>
                <option value="mbari_315k_yolov8">
                  Deep-Sea Exploration (MBARI YOLOv8)
                </option>
                <option value="marine_detection_v1">
                  Custom Research Model (YOLO11n Pilot)
                </option>
              </select>
              <p className="mt-2 text-[11px] text-[#EAF4F5]/60">
                Automatic model routing is not enabled; the first two modes use the same
                general marine vocabulary until representative validation is available.
              </p>
            </div>

            <div>
              <div className="flex justify-between">
                <span className="font-semibold uppercase tracking-wider text-[#64D8E8]">
                  Confidence Threshold
                </span>
                <span className="font-mono text-[#EAF4F5]">
                  {(confidence * 100).toFixed(0)}%
                </span>
              </div>
              <input
                type="range"
                min={0.1}
                max={0.85}
                step={0.05}
                value={confidence}
                disabled={Boolean(isRunning)}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="mt-1.5 w-full accent-[#64D8E8]"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block font-semibold uppercase tracking-wider text-[#64D8E8]">
                  Sampling Interval
                </label>
                <select
                  value={sampleInterval}
                  disabled={Boolean(isRunning)}
                  onChange={(e) => setSampleInterval(Number(e.target.value))}
                  className="mt-1.5 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2.5 py-2 text-[#EAF4F5]"
                >
                  <option value={0.5}>Every 0.5s (finer tracking)</option>
                  <option value={1.0}>Every 1.0s (balanced CPU)</option>
                  <option value={2.0}>Every 2.0s (faster CPU)</option>
                  <option value={5.0}>Every 5.0s (long dives)</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold uppercase tracking-wider text-[#64D8E8]">
                  Max Duration Cap
                </label>
                <select
                  value={durationLimit}
                  disabled={Boolean(isRunning)}
                  onChange={(e) => setDurationLimit(Number(e.target.value))}
                  className="mt-1.5 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2.5 py-2 text-[#EAF4F5]"
                >
                  <option value={120}>120s (Recommended CPU)</option>
                  <option value={300}>300s (Extended clip)</option>
                  <option value={600}>600s (Maximum cap)</option>
                </select>
              </div>
            </div>

            {!isRunning ? (
              <button
                type="button"
                disabled={!file}
                onClick={handleStartAnalysis}
                className="flex w-full items-center justify-center gap-2 rounded-full bg-[#087E8B] px-6 py-3.5 text-sm font-semibold text-[#EAF4F5] hover:bg-[#0A98A8] disabled:opacity-45"
              >
                <Film className="h-4 w-4" />
                Analyse Underwater Video
              </button>
            ) : (
              <button
                type="button"
                onClick={handleCancelJob}
                className="flex w-full items-center justify-center gap-2 rounded-full border border-rose-400/50 bg-rose-950/50 px-6 py-3.5 text-sm font-semibold text-rose-100 hover:bg-rose-950/80"
              >
                <Square className="h-4 w-4" />
                Cancel Analysis
              </button>
            )}

            {/* Job Progress Bar */}
            {job && (
              <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/80 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono uppercase text-[#64D8E8]">
                    Status: {job.status}
                  </span>
                  <span className="font-mono text-[#EAF4F5]">
                    {job.progress.toFixed(0)}%
                  </span>
                </div>
                <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-[#0A3145]">
                  <div
                    className="h-full bg-[#64D8E8] transition-all duration-300"
                    style={{ width: `${job.progress}%` }}
                  />
                </div>
                <p className="mt-2 text-[11px] text-[#EAF4F5]/75">
                  {job.current_stage} ({job.frames_processed}/
                  {job.total_frames_to_process} sampled frames)
                </p>
                {job.error_message && (
                  <p className="mt-1 text-[11px] text-rose-300">{job.error_message}</p>
                )}
              </div>
            )}
          </div>
        </section>

        {/* Right: Video Player + Results + Expedition Timeline */}
        <section className="space-y-6 lg:col-span-7">
          {activeVideoSrc ? (
            <div className="overflow-hidden rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-4">
              {result && (
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex gap-2 text-xs">
                    <button
                      type="button"
                      onClick={() => setVideoSourceMode("original")}
                      className={`rounded-full px-3.5 py-1.5 font-medium ${
                        videoSourceMode === "original"
                          ? "bg-[#087E8B] text-white"
                          : "border border-[#0A3145] bg-[#020B13] text-[#EAF4F5]/75"
                      }`}
                    >
                      Original Video
                    </button>
                    {result.annotated_video_url && (
                      <button
                        type="button"
                        onClick={() => setVideoSourceMode("annotated")}
                        className={`rounded-full px-3.5 py-1.5 font-medium ${
                          videoSourceMode === "annotated"
                            ? "bg-[#087E8B] text-white"
                            : "border border-[#0A3145] bg-[#020B13] text-[#EAF4F5]/75"
                        }`}
                      >
                        Annotated AI Video ({result.annotated_video_codec})
                      </button>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={() => setJournalOpen(true)}
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#F3EBDD] px-4 py-1.5 text-xs font-semibold text-[#1A252C]"
                  >
                    <NotebookPen className="h-3.5 w-3.5" />
                    Save Dive to Journal
                  </button>
                </div>
              )}

              <video
                ref={videoRef}
                key={activeVideoSrc}
                src={activeVideoSrc}
                controls
                onLoadedMetadata={(e) => {
                  const v = e.currentTarget;
                  if (!videoMeta && v.duration) {
                    setVideoMeta({
                      duration: v.duration,
                      width: v.videoWidth,
                      height: v.videoHeight,
                    });
                  }
                }}
                className="max-h-[420px] w-full rounded-xl bg-black"
              />
              {result?.annotated_video_note && (
                <p className="mt-2 text-[11px] text-amber-200/80">
                  {result.annotated_video_note}
                </p>
              )}
            </div>
          ) : (
            <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-[#0A3145] bg-[#061826]/40 p-10 text-center">
              <Film className="h-10 w-10 text-[#64D8E8]/50" />
              <h2 className="mt-3 font-serif text-2xl font-semibold text-[#EAF4F5]">
                Underwater Video Stage
              </h2>
              <p className="mt-2 max-w-md text-sm text-[#EAF4F5]/70">
                Upload a short underwater clip to preview footage, track organisms
                with ByteTrack, and click timeline snapshots to seek directly to
                observations.
              </p>
            </div>
          )}

          {result && (
            <>
              {/* Summary & Scientific Counting Methodology */}
              <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
                    Observation Summary
                  </h2>
                  <span className="font-mono text-xs text-[#64D8E8]">
                    {result.frames_sampled} sampled frames ·{" "}
                    {(result.processing_time_ms / 1000).toFixed(1)}s CPU
                  </span>
                </div>
                <p className="mt-2 text-sm text-[#EAF4F5]/85">
                  {result.observation_summary}
                </p>
                <p className="mt-2 text-xs text-[#EAF4F5]/60">
                  Labels and confidence values are model predictions, not verified
                  identifications. Broad categories are not species confirmations.
                </p>
                <div className="mt-4 grid grid-cols-3 gap-3 text-center text-xs">
                  <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/70 p-3">
                    <span className="block font-mono text-lg text-[#EAF4F5]">
                      {result.total_frame_detections}
                    </span>
                    <span className="text-[#EAF4F5]/65">Per-Frame Detections</span>
                  </div>
                  <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/70 p-3">
                    <span className="block font-mono text-lg text-[#64D8E8]">
                      {result.total_estimated_tracks}
                    </span>
                    <span className="text-[#EAF4F5]/65">Estimated Tracks</span>
                  </div>
                  <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/70 p-3">
                    <span className="block font-mono text-lg text-[#EAF4F5]">
                      {result.duration_sec.toFixed(1)}s
                    </span>
                    <span className="text-[#EAF4F5]/65">Clip Duration</span>
                  </div>
                </div>
                <p className="mt-3 rounded-lg border border-amber-400/25 bg-amber-950/20 p-3 text-[11px] leading-relaxed text-amber-100/90">
                  {result.counting_methodology}
                </p>
              </div>

              {/* Tracked Categories */}
              {result.categories.length > 0 && (
                <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
                  <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
                    Detected &amp; Tracked Categories
                  </h2>
                  <div className="mt-3 space-y-2.5">
                    {result.categories.map((cat) => (
                      <div
                        key={cat.raw_label}
                        className="flex flex-col justify-between gap-2 rounded-xl border border-[#0A3145] bg-[#020B13]/65 p-3.5 sm:flex-row sm:items-center"
                      >
                        <div>
                          <p className="font-serif text-lg font-semibold text-[#EAF4F5]">
                            {cat.common_name || cat.scientific_name || cat.raw_label}{" "}
                            <span className="font-mono text-xs font-normal text-[#64D8E8]">
                              [{cat.taxonomic_rank.replace(/_/g, " ")}]
                            </span>
                          </p>
                          <p className="text-xs text-[#EAF4F5]/70">
                            {cat.estimated_track_count} est. track(s) ·{" "}
                            {cat.per_frame_detections} frame detection(s) · Max
                            conf: {(cat.max_confidence * 100).toFixed(1)}%
                          </p>
                        </div>
                        {cat.taxon_query && (
                          <div className="flex gap-2 text-xs">
                            <Link
                              to={`/encyclopedia?q=${encodeURIComponent(
                                cat.taxon_query
                              )}`}
                              className="inline-flex items-center gap-1 rounded-full border border-[#0A3145] bg-[#061826] px-3 py-1 text-[#EAF4F5] hover:border-[#64D8E8]"
                            >
                              <BookOpen className="h-3 w-3 text-[#64D8E8]" />
                              Info
                            </Link>
                            <Link
                              to={`/atlas?q=${encodeURIComponent(cat.taxon_query)}`}
                              className="inline-flex items-center gap-1 rounded-full border border-[#64D8E8]/40 bg-[#0A3145]/50 px-3 py-1 text-[#64D8E8]"
                            >
                              <Globe2 className="h-3 w-3" />
                              Atlas
                            </Link>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Visual Expedition Timeline */}
              <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
                <div className="flex items-center gap-2">
                  <Clock className="h-5 w-5 text-[#64D8E8]" />
                  <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
                    Expedition Timeline ({result.timeline.length})
                  </h2>
                </div>
                <p className="mt-1 text-xs text-[#EAF4F5]/65">
                  Click any timestamp observation to jump the video player to that
                  moment.
                </p>

                {result.timeline.length === 0 ? (
                  <p className="mt-4 text-sm text-[#EAF4F5]/70">
                    No timeline events recorded above the confidence threshold.
                  </p>
                ) : (
                  <div className="mt-4 space-y-3 border-l-2 border-[#087E8B]/50 pl-4">
                    {result.timeline.map((obs) => (
                      <button
                        key={obs.observation_id}
                        type="button"
                        onClick={() => seekToTimestamp(obs.timestamp_sec)}
                        className="group flex w-full flex-col gap-3 rounded-xl border border-[#0A3145] bg-[#020B13]/75 p-3.5 text-left transition hover:border-[#64D8E8] sm:flex-row sm:items-center"
                      >
                        {obs.snapshot_url && (
                          <img
                            src={resolveMediaUrl(obs.snapshot_url)}
                            alt={`Observation at ${obs.timestamp_formatted}`}
                            className="h-20 w-32 shrink-0 rounded-lg border border-[#0A3145] object-cover"
                          />
                        )}
                        <div className="flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="inline-flex items-center gap-1 rounded-full bg-[#087E8B]/25 px-2.5 py-0.5 font-mono text-xs font-semibold text-[#64D8E8]">
                              <Play className="h-3 w-3" />
                              {obs.timestamp_formatted}
                            </span>
                            <span className="font-serif text-lg font-semibold text-[#EAF4F5] group-hover:text-[#64D8E8]">
                              {obs.common_name || obs.raw_label}
                            </span>
                            {obs.uncertain && (
                              <span className="rounded-full border border-amber-400/40 bg-amber-950/50 px-2 py-0.5 text-[10px] text-amber-200">
                                Uncertain
                              </span>
                            )}
                            {obs.track_id !== null && obs.track_id !== undefined && (
                              <span className="font-mono text-[11px] text-[#EAF4F5]/70">
                                Track #{obs.track_id}
                              </span>
                            )}
                            <span className="font-mono text-[11px] text-[#64D8E8]">
                              {(obs.confidence * 100).toFixed(0)}%
                            </span>
                          </div>
                          <p className="mt-1 text-xs text-[#EAF4F5]/75">
                            {obs.description}
                          </p>
                        </div>
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Integrated Marine AI Assistant */}
              <MarineAssistantPanel
                analysisId={result.analysis_id}
                contextKind="video"
              />
            </>
          )}
        </section>
      </div>

      {/* Save Video Dive to Journal Modal */}
      {journalOpen && result && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#020B13]/80 p-4 backdrop-blur-sm"
        >
          <form
            onSubmit={handleSaveJournal}
            className="journal-parchment w-full max-w-lg rounded-2xl border border-[#CBBBA0] p-6 shadow-2xl"
          >
            <h2 className="font-serif text-2xl font-semibold text-[#1A252C]">
              Save Video Dive to Field Journal
            </h2>
            <div className="mt-4 space-y-3 text-sm">
              <input
                type="text"
                required
                value={journalTitle}
                onChange={(e) => setJournalTitle(e.target.value)}
                className="w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
              />
              <textarea
                rows={3}
                value={journalNotes}
                onChange={(e) => setJournalNotes(e.target.value)}
                placeholder="Expedition notes, current speed, visibility..."
                className="w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
              />
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  value={obsLocation}
                  onChange={(e) => setObsLocation(e.target.value)}
                  placeholder="Location (optional)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
                <input
                  type="number"
                  step="0.1"
                  value={obsDepth}
                  onChange={(e) => setObsDepth(e.target.value)}
                  placeholder="Depth (m)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
                <input
                  type="number"
                  step="0.1"
                  value={waterTemp}
                  onChange={(e) => setWaterTemp(e.target.value)}
                  placeholder="Temp (°C)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
              </div>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setJournalOpen(false)}
                className="rounded-full border border-[#B8A78B] px-4 py-2 text-xs text-[#463B2F]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingJournal}
                className="rounded-full bg-[#061826] px-5 py-2 text-xs font-semibold text-[#F3EBDD]"
              >
                {savingJournal ? "Saving…" : "Save Dive Log"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
