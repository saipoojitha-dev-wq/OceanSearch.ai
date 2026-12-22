import React, { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  Camera,
  CheckCircle2,
  Download,
  Globe2,
  Loader2,
  NotebookPen,
  RefreshCw,
  Sparkles,
  Trash2,
  UploadCloud,
} from "lucide-react";
import EditorialMasthead from "../components/EditorialMasthead";
import ImageCompareSlider from "../components/ImageCompareSlider";
import MarineAssistantPanel from "../components/MarineAssistantPanel";
import {
  analyzeImage,
  createJournalEntry,
  getModels,
  resolveMediaUrl,
} from "../services/api";

const MAX_MB = 20;
const ALLOWED_MIME = new Set(["image/jpeg", "image/jpg", "image/png"]);

export default function PhotoExplorerPage() {
  const fileInputRef = useRef(null);

  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState("automatic_marine_discovery");
  const [confidence, setConfidence] = useState(0.25);
  const [classifySpecies, setClassifySpecies] = useState(false);
  const [enhance, setEnhance] = useState(false);
  const [colorCorrection, setColorCorrection] = useState(true);
  const [runOnEnhanced, setRunOnEnhanced] = useState(false);

  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const [compareTarget, setCompareTarget] = useState("annotated"); // "annotated" | "enhanced"

  // Save to Journal modal state
  const [journalModalOpen, setJournalModalOpen] = useState(false);
  const [journalTitle, setJournalTitle] = useState("");
  const [journalNotes, setJournalNotes] = useState("");
  const [obsLocation, setObsLocation] = useState("");
  const [obsDepth, setObsDepth] = useState("");
  const [waterTemp, setWaterTemp] = useState("");
  const [savingJournal, setSavingJournal] = useState(false);
  const [savedJournalId, setSavedJournalId] = useState(null);

  useEffect(() => {
    getModels()
      .then((res) => {
        setModels(res.models || []);
      })
      .catch((err) => {
        setError(`Could not load model metadata: ${err.message}`);
      });
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const activeModel = useMemo(
    () => models.find((m) => m.id === selectedModelId) || null,
    [models, selectedModelId]
  );

  function handleSelectFile(candidate) {
    if (!candidate) return;
    setError(null);
    setSavedJournalId(null);

    const extOk = /\.(jpe?g|png)$/i.test(candidate.name || "");
    if (!ALLOWED_MIME.has(candidate.type) && !extOk) {
      setError(
        "Unsupported file type. Please upload a valid JPG, JPEG, or PNG underwater photograph."
      );
      return;
    }
    if (candidate.size > MAX_MB * 1024 * 1024) {
      setError(`File exceeds ${MAX_MB} MB limit. Please select a smaller photograph.`);
      return;
    }
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(candidate);
    setPreviewUrl(URL.createObjectURL(candidate));
    setResult(null);
  }

  function clearFile() {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(null);
    setPreviewUrl(null);
    setResult(null);
    setError(null);
    setSavedJournalId(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  async function handleAnalyze() {
    if (!file) {
      setError("Please select an underwater photograph first.");
      return;
    }
    setAnalyzing(true);
    setError(null);
    setSavedJournalId(null);
    try {
      const data = await analyzeImage({
        file,
        modelId: selectedModelId,
        confidenceThreshold: confidence,
        enhance,
        colorCorrection,
        runOnEnhanced,
        classifySpecies,
      });
      setResult(data);
      setCompareTarget("annotated");
      const topLabel =
        data.grouped_counts?.[0]?.common_name ||
        data.grouped_counts?.[0]?.scientific_name ||
        data.grouped_counts?.[0]?.raw_label ||
        "Underwater Observation";
      setJournalTitle(`Marine Photograph — ${topLabel}`);
    } catch (err) {
      setError(err.message || "Analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function handleDownloadAnnotated() {
    if (!result?.annotated_url) return;
    const url = resolveMediaUrl(result.annotated_url);
    try {
      const resp = await fetch(url);
      const blob = await resp.blob();
      const objUrl = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = objUrl;
      link.download = `oceansearch_${result.analysis_id}_annotated.png`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(objUrl);
    } catch (err) {
      setError(`Failed to download annotated image: ${err.message}`);
    }
  }

  async function handleSaveJournal(e) {
    e.preventDefault();
    if (!result) return;
    setSavingJournal(true);
    setError(null);
    try {
      const created = await createJournalEntry({
        title: journalTitle.trim() || "Underwater Expedition Photograph",
        analysis_id: result.analysis_id,
        entry_type: "photo",
        personal_notes: journalNotes.trim(),
        observation_location: obsLocation.trim() || null,
        observation_depth_m: obsDepth !== "" ? Number(obsDepth) : null,
        water_temp_c: waterTemp !== "" ? Number(waterTemp) : null,
      });
      setSavedJournalId(created.id);
      setJournalModalOpen(false);
    } catch (err) {
      setError(`Could not save journal entry: ${err.message}`);
    } finally {
      setSavingJournal(false);
    }
  }

  const rightCompareUrl =
    compareTarget === "enhanced" && result?.enhanced_url
      ? resolveMediaUrl(result.enhanced_url)
      : resolveMediaUrl(result?.annotated_url);

  const rightCompareLabel =
    compareTarget === "enhanced" && result?.enhanced_url
      ? "CLAHE Enhanced (Inspection Aid)"
      : `AI Annotated (${result?.model_id || ""})`;

  return (
    <div className="expedition-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <EditorialMasthead
        eyebrow="A still moment beneath the surface"
        title="Photo Explorer"
        description="Bring an image from the deep. Discover what might be living in it."
        image="https://upload.wikimedia.org/wikipedia/commons/8/8d/NOAA_divers_coral_reef_Pagan_2022.png"
        alt="Marine scientists exploring a coral reef"
        attribution="NOAA Fisheries / Damaris Torres-Pulliza · Public domain"
        attributionUrl="https://commons.wikimedia.org/wiki/File:NOAA_divers_coral_reef_Pagan_2022.png"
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
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="h-5 w-5 text-emerald-300" />
            <span>Saved discovery to your Digital Marine Field Journal.</span>
          </div>
          <Link
            to={`/journal?entry=${savedJournalId}`}
            className="rounded-full bg-emerald-500/20 px-4 py-1.5 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/30"
          >
            View in Field Journal →
          </Link>
        </div>
      )}

      {/* Control & Upload Workspace */}
      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left: Upload & Configuration */}
        <section className="space-y-6 lg:col-span-5">
          {/* Dropzone */}
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragActive(true);
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragActive(false);
              handleSelectFile(e.dataTransfer.files?.[0]);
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
              accept=".jpg,.jpeg,.png,image/jpeg,image/png"
              className="sr-only"
              id="photo-upload-input"
              onChange={(e) => handleSelectFile(e.target.files?.[0])}
            />

            {!previewUrl ? (
              <label
                htmlFor="photo-upload-input"
                className="flex cursor-pointer flex-col items-center py-8 text-center"
              >
                <span className="flex h-14 w-14 items-center justify-center rounded-full border border-[#64D8E8]/35 bg-[#020B13] text-[#64D8E8]">
                  <UploadCloud className="h-7 w-7" />
                </span>
                <span className="mt-4 font-serif text-xl font-semibold text-[#EAF4F5]">
                  Drop underwater photograph here
                </span>
                <span className="mt-1.5 text-xs text-[#EAF4F5]/65">
                  or click to browse · JPG, JPEG, PNG up to {MAX_MB} MB
                </span>
              </label>
            ) : (
              <div className="space-y-4">
                <div className="relative overflow-hidden rounded-xl border border-[#0A3145] bg-[#020B13]">
                  <img
                    src={previewUrl}
                    alt="Uploaded underwater photograph preview"
                    className="max-h-64 w-full object-contain"
                  />
                </div>
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#EAF4F5]/75">
                  <span className="truncate font-mono">{file?.name}</span>
                  <div className="flex items-center gap-2">
                    <label
                      htmlFor="photo-upload-input"
                      className="inline-flex cursor-pointer items-center gap-1 rounded-full border border-[#0A3145] bg-[#020B13] px-3 py-1 hover:border-[#64D8E8]"
                    >
                      <RefreshCw className="h-3 w-3" />
                      Replace
                    </label>
                    <button
                      type="button"
                      onClick={clearFile}
                      className="inline-flex items-center gap-1 rounded-full border border-rose-500/30 bg-rose-950/30 px-3 py-1 text-rose-200 hover:bg-rose-950/60"
                    >
                      <Trash2 className="h-3 w-3" />
                      Remove
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Model & Inference Settings */}
          <div className="space-y-5 rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-6">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#64D8E8]">
                AI Detection Model
              </label>
              <div className="mt-2.5 space-y-2.5">
                {[
                  {
                    id: "automatic_marine_discovery",
                    title: "Automatic Marine Discovery",
                    desc: "General marine vocabulary using YOLO-World; automatic cross-model routing is not enabled yet",
                  },
                  {
                    id: "general_marine_animals",
                    title: "General Marine Animals",
                    desc: "YOLO-World marine categories for turtles, sharks, mammals, fish, invertebrates and coral",
                  },
                  {
                    id: "mbari_315k_yolov8",
                    title: "Deep-Sea Exploration",
                    desc: "MBARI 315k YOLOv8 (499 taxa, groups and ROV classes)",
                  },
                  {
                    id: "marine_detection_v1",
                    title: "Custom Research Model",
                    desc: "Custom-trained YOLO11n pilot (Deepsea Sole & Sea Urchin)",
                  },
                ].map((opt) => (
                  <label
                    key={opt.id}
                    className={`flex cursor-pointer items-start gap-3 rounded-xl border p-3.5 transition ${
                      selectedModelId === opt.id
                        ? "border-[#64D8E8]/60 bg-[#0A3145]/60"
                        : "border-[#0A3145] bg-[#020B13]/60 hover:border-[#087E8B]"
                    }`}
                  >
                    <input
                      type="radio"
                      name="model_id"
                      value={opt.id}
                      checked={selectedModelId === opt.id}
                      onChange={() => setSelectedModelId(opt.id)}
                      className="mt-1 accent-[#64D8E8]"
                    />
                    <div>
                      <p className="text-sm font-semibold text-[#EAF4F5]">
                        {opt.title}
                      </p>
                      <p className="text-xs text-[#EAF4F5]/70">{opt.desc}</p>
                    </div>
                  </label>
                ))}
              </div>
              {activeModel && !activeModel.exists && !activeModel.downloadable && (
                <p className="mt-2 text-xs text-rose-300">
                  Model weights file ({activeModel.file_name}) is missing on disk.
                </p>
              )}
              {activeModel?.downloadable && !activeModel.exists && (
                <p className="mt-2 text-xs text-[#EAF4F5]/60">
                  YOLO-World weights download automatically the first time this mode runs.
                </p>
              )}
            </div>

            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-3.5">
              <input
                type="checkbox"
                checked={classifySpecies}
                onChange={(event) => setClassifySpecies(event.target.checked)}
                className="mt-0.5 accent-[#64D8E8]"
              />
              <span>
                <span className="block text-sm font-semibold text-[#EAF4F5]">
                  Optional BioCLIP species refinement
                </span>
                <span className="mt-1 block text-xs text-[#EAF4F5]/65">
                  Locally compares detected animal crops with a limited species list. It may keep
                  the broader label when the result is uncertain; first use downloads BioCLIP weights.
                </span>
              </span>
            </label>

            <div>
              <div className="flex items-center justify-between text-xs">
                <label
                  htmlFor="conf-slider"
                  className="font-semibold uppercase tracking-wider text-[#64D8E8]"
                >
                  Confidence Threshold
                </label>
                <span className="font-mono text-[#EAF4F5]">
                  {(confidence * 100).toFixed(0)}%
                </span>
              </div>
              <input
                id="conf-slider"
                type="range"
                min={0.05}
                max={0.9}
                step={0.05}
                value={confidence}
                onChange={(e) => setConfidence(Number(e.target.value))}
                className="mt-2 w-full accent-[#64D8E8]"
              />
              <p className="mt-1 text-[11px] text-[#EAF4F5]/55">
                Low-confidence detections and conflicting labels are flagged as uncertain
                identifications.
              </p>
            </div>

            {/* Underwater Enhancement Controls */}
            <div className="space-y-2.5 border-t border-[#0A3145] pt-4">
              <label className="flex cursor-pointer items-center justify-between gap-3">
                <span className="flex items-center gap-2 text-sm text-[#EAF4F5]">
                  <Sparkles className="h-4 w-4 text-[#64D8E8]" />
                  Apply OpenCV Underwater Enhancement (CLAHE)
                </span>
                <input
                  type="checkbox"
                  checked={enhance}
                  onChange={(e) => setEnhance(e.target.checked)}
                  className="h-4 w-4 accent-[#64D8E8]"
                />
              </label>

              {enhance && (
                <div className="space-y-2 rounded-xl border border-[#0A3145] bg-[#020B13]/65 p-3 text-xs text-[#EAF4F5]/80">
                  <label className="flex cursor-pointer items-center justify-between">
                    <span>Include gentle underwater color balance</span>
                    <input
                      type="checkbox"
                      checked={colorCorrection}
                      onChange={(e) => setColorCorrection(e.target.checked)}
                      className="accent-[#64D8E8]"
                    />
                  </label>
                  <label className="flex cursor-pointer items-center justify-between">
                    <span>Run detection on enhanced copy instead of raw</span>
                    <input
                      type="checkbox"
                      checked={runOnEnhanced}
                      onChange={(e) => setRunOnEnhanced(e.target.checked)}
                      className="accent-[#64D8E8]"
                    />
                  </label>
                  <p className="text-[11px] text-amber-200/80">
                    Original raw image is always preserved. Enhanced output is
                    labelled as a visual inspection aid, not raw evidence.
                  </p>
                </div>
              )}
            </div>

            <button
              type="button"
              disabled={!file || analyzing}
              onClick={handleAnalyze}
              className="flex w-full items-center justify-center gap-2 rounded-full bg-[#087E8B] px-6 py-3.5 text-sm font-semibold text-[#EAF4F5] shadow-[0_0_24px_rgba(8,126,139,0.4)] transition hover:bg-[#0A98A8] disabled:cursor-not-allowed disabled:opacity-45"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Running Local YOLO Inference…
                </>
              ) : (
                <>
                  <Camera className="h-4 w-4" />
                  Analyse Marine Life
                </>
              )}
            </button>
          </div>
        </section>

        {/* Right: Results Stage */}
        <section className="space-y-6 lg:col-span-7">
          {!result && !analyzing && (
            <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[#0A3145] bg-[#061826]/40 p-10 text-center">
              <Camera className="h-10 w-10 text-[#64D8E8]/50" />
              <h2 className="mt-4 font-serif text-2xl font-semibold text-[#EAF4F5]">
                Ready for Underwater Inspection
              </h2>
              <p className="mt-2 max-w-md text-sm text-[#EAF4F5]/70">
                Upload a photograph and select Analyse Marine Life to inspect real
                CPU inference results, taxonomic groupings, and journal archiving.
              </p>
            </div>
          )}

          {analyzing && (
            <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[#64D8E8]/30 bg-[#061826]/55 p-10 text-center">
              <Loader2 className="h-10 w-10 animate-spin text-[#64D8E8]" />
              <h2 className="mt-4 font-serif text-2xl font-semibold text-[#EAF4F5]">
                Analysing underwater photograph on CPU…
              </h2>
              <p className="mt-2 max-w-md text-xs text-[#EAF4F5]/70">
                The first run lazily loads the selected YOLO weights into memory;
                subsequent requests reuse the cached model.
              </p>
            </div>
          )}

          {result && !analyzing && (
            <>
              {/* Visual Comparison + Actions */}
              <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-mono text-xs text-[#64D8E8]">
                      {result.model_name} · {result.processing_time_ms.toFixed(0)} ms
                      on {result.device_used.toUpperCase()}
                    </p>
                    <p className="mt-1 text-sm text-[#EAF4F5]/90">
                      {result.status_message}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleDownloadAnnotated}
                      className="inline-flex items-center gap-1.5 rounded-full border border-[#0A3145] bg-[#020B13] px-3.5 py-2 text-xs font-medium text-[#EAF4F5] hover:border-[#64D8E8]"
                    >
                      <Download className="h-3.5 w-3.5 text-[#64D8E8]" />
                      Download Annotated
                    </button>
                    <button
                      type="button"
                      onClick={() => setJournalModalOpen(true)}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#F3EBDD] px-4 py-2 text-xs font-semibold text-[#1A252C] transition hover:bg-[#E6DAC5]"
                    >
                      <NotebookPen className="h-3.5 w-3.5" />
                      Save to Journal
                    </button>
                  </div>
                </div>

                {result.enhanced_url && (
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-400/25 bg-amber-950/20 px-3.5 py-2 text-xs text-amber-100">
                    <span>{result.enhancement_disclaimer}</span>
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        onClick={() => setCompareTarget("annotated")}
                        className={`rounded-full px-2.5 py-1 ${
                          compareTarget === "annotated"
                            ? "bg-[#087E8B] text-white"
                            : "bg-[#020B13] text-[#EAF4F5]/75"
                        }`}
                      >
                        Compare Annotated
                      </button>
                      <button
                        type="button"
                        onClick={() => setCompareTarget("enhanced")}
                        className={`rounded-full px-2.5 py-1 ${
                          compareTarget === "enhanced"
                            ? "bg-[#087E8B] text-white"
                            : "bg-[#020B13] text-[#EAF4F5]/75"
                        }`}
                      >
                        Compare Enhanced
                      </button>
                    </div>
                  </div>
                )}

                <ImageCompareSlider
                  leftSrc={resolveMediaUrl(result.original_url)}
                  leftLabel="Original Photograph"
                  rightSrc={rightCompareUrl}
                  rightLabel={rightCompareLabel}
                />
              </div>

              {/* Grouped Species / Label Counts */}
              <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-5">
                <p className="mb-3 text-xs text-[#EAF4F5]/60">
                  Model labels and confidence scores are predictions, not verified identifications.
                  Broad labels are retained when species-level classification is uncertain.
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#0A3145] pb-3">
                  <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
                    Recognized Marine Organisms &amp; Labels (
                    {result.detection_count})
                  </h2>
                  <span className="font-mono text-xs text-[#EAF4F5]/65">
                    Uncertain identifications: {result.uncertain_count}
                  </span>
                </div>

                {result.grouped_counts.length === 0 ? (
                  <div className="mt-4 rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-5 text-sm text-[#EAF4F5]/80">
                    No supported marine organisms were confidently detected at{" "}
                    {(result.confidence_threshold * 100).toFixed(0)}% confidence. Try
                    lowering the confidence threshold, switching models, or enabling
                    CLAHE underwater enhancement.
                  </div>
                ) : (
                  <div className="mt-4 space-y-3">
                    {result.grouped_counts.map((grp) => (
                      <div
                        key={`${grp.raw_label}-${grp.scientific_name || ""}`}
                        className="flex flex-col justify-between gap-3 rounded-xl border border-[#0A3145] bg-[#020B13]/65 p-4 sm:flex-row sm:items-center"
                      >
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <h3 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                              {grp.common_name || grp.scientific_name || grp.raw_label}
                            </h3>
                            <span className="rounded-full border border-[#087E8B]/50 bg-[#087E8B]/20 px-2.5 py-0.5 font-mono text-[11px] uppercase text-[#64D8E8]">
                              {grp.taxonomic_rank.replace(/_/g, " ")}
                            </span>
                            {grp.uncertain_detections > 0 && (
                              <span className="rounded-full border border-amber-400/40 bg-amber-950/50 px-2.5 py-0.5 text-[11px] text-amber-200">
                                Uncertain ({grp.uncertain_detections})
                              </span>
                            )}
                          </div>
                          <p className="mt-1 text-xs text-[#EAF4F5]/70">
                            {grp.scientific_name ? (
                              <span className="italic">{grp.scientific_name}</span>
                            ) : (
                              <span>Model label: {grp.raw_label}</span>
                            )}{" "}
                            · {grp.category} · Max conf:{" "}
                            <span className="font-mono text-[#64D8E8]">
                              {(grp.max_confidence * 100).toFixed(1)}%
                            </span>
                          </p>
                        </div>

                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded-lg border border-[#0A3145] bg-[#061826] px-3 py-1 font-mono text-xs text-[#EAF4F5]">
                            Count: {grp.count}
                          </span>
                          {grp.taxon_query && (
                            <>
                              <Link
                                to={`/encyclopedia?q=${encodeURIComponent(
                                  grp.taxon_query
                                )}`}
                                className="inline-flex items-center gap-1 rounded-full border border-[#0A3145] bg-[#061826] px-3 py-1 text-xs text-[#EAF4F5] hover:border-[#64D8E8]"
                              >
                                <BookOpen className="h-3.5 w-3.5 text-[#64D8E8]" />
                                Species Info
                              </Link>
                              <Link
                                to={`/atlas?q=${encodeURIComponent(
                                  grp.taxon_query
                                )}`}
                                className="inline-flex items-center gap-1 rounded-full border border-[#64D8E8]/40 bg-[#0A3145]/50 px-3 py-1 text-xs text-[#64D8E8] hover:bg-[#0A3145]"
                              >
                                <Globe2 className="h-3.5 w-3.5" />
                                Ocean Atlas
                              </Link>
                            </>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Per-box detailed list */}
                {result.detections.length > 0 && (
                  <details className="mt-5 rounded-xl border border-[#0A3145] bg-[#020B13]/50 p-4">
                    <summary className="cursor-pointer text-xs font-semibold uppercase tracking-wider text-[#64D8E8]">
                      Inspect Individual Detections &amp; Taxonomic Notes (
                      {result.detections.length})
                    </summary>
                    <div className="mt-3 space-y-2 text-xs">
                      {result.detections.map((d) => (
                        <div
                          key={d.detection_id}
                          className="rounded-lg border border-[#0A3145]/70 bg-[#061826]/60 p-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-semibold text-[#EAF4F5]">
                              {d.common_name || d.raw_label}{" "}
                              {d.scientific_name && (
                                <span className="italic font-normal text-[#EAF4F5]/75">
                                  ({d.scientific_name})
                                </span>
                              )}
                            </span>
                            <span className="font-mono text-[#64D8E8]">
                              {(d.confidence * 100).toFixed(1)}% · [
                              {Math.round(d.bbox.x1)}, {Math.round(d.bbox.y1)},{" "}
                              {Math.round(d.bbox.x2)}, {Math.round(d.bbox.y2)}]
                            </span>
                          </div>
                          <p className="mt-1 text-[#EAF4F5]/70">
                            {d.identification_note}
                          </p>
                        </div>
                      ))}
                    </div>
                  </details>
                )}
              </div>

              <MarineAssistantPanel
                analysisId={result.analysis_id}
                contextKind="photo"
              />
            </>
          )}
        </section>
      </div>

      {/* Save to Journal Modal */}
      {journalModalOpen && result && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="save-journal-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#020B13]/80 p-4 backdrop-blur-sm"
        >
          <form
            onSubmit={handleSaveJournal}
            className="journal-parchment w-full max-w-lg rounded-2xl border border-[#CBBBA0] p-6 shadow-2xl"
          >
            <h2
              id="save-journal-title"
              className="font-serif text-2xl font-semibold text-[#1A252C]"
            >
              Archive to Digital Marine Field Journal
            </h2>
            <p className="mt-1 text-xs text-[#463B2F]">
              Leave location, depth, and temperature blank unless directly recorded by
              your expedition or camera sensor.
            </p>

            <div className="mt-4 space-y-3 text-sm">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#463B2F]">
                  Expedition Entry Title
                </label>
                <input
                  type="text"
                  required
                  value={journalTitle}
                  onChange={(e) => setJournalTitle(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-[#463B2F]">
                  Field Notes
                </label>
                <textarea
                  rows={3}
                  value={journalNotes}
                  onChange={(e) => setJournalNotes(e.target.value)}
                  placeholder="Substrate characteristics, visibility, organism behaviour..."
                  className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <div className="sm:col-span-3">
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#463B2F]">
                    Observed Location (optional)
                  </label>
                  <input
                    type="text"
                    value={obsLocation}
                    onChange={(e) => setObsLocation(e.target.value)}
                    placeholder="e.g., Monterey Canyon ROV Dive"
                    className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#463B2F]">
                    Depth (m)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    min="0"
                    value={obsDepth}
                    onChange={(e) => setObsDepth(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#463B2F]">
                    Water Temp (°C)
                  </label>
                  <input
                    type="number"
                    step="0.1"
                    value={waterTemp}
                    onChange={(e) => setWaterTemp(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
                  />
                </div>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setJournalModalOpen(false)}
                className="rounded-full border border-[#B8A78B] px-4 py-2 text-xs font-medium text-[#463B2F]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingJournal}
                className="rounded-full bg-[#061826] px-5 py-2 text-xs font-semibold text-[#F3EBDD] hover:bg-[#0A3145] disabled:opacity-50"
              >
                {savingJournal ? "Archiving…" : "Save Entry"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
