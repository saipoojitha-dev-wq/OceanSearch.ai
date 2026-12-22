import React, { useEffect, useState } from "react";
import { Cpu, Database, ExternalLink, Search, Shield } from "lucide-react";
import EditorialMasthead from "../components/EditorialMasthead";
import { getHealth, getModelLabels, getModels } from "../services/api";

export default function AboutPage() {
  const [modelsData, setModelsData] = useState(null);
  const [health, setHealth] = useState(null);
  const [selectedModelId, setSelectedModelId] = useState("automatic_marine_discovery");
  const [labelQuery, setLabelQuery] = useState("");
  const [labelsResult, setLabelsResult] = useState(null);
  const [loadingLabels, setLoadingLabels] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([getModels(), getHealth()])
      .then(([m, h]) => {
        setModelsData(m);
        setHealth(h);
      })
      .catch((err) => setError(err.message));
  }, []);

  useEffect(() => {
    let active = true;
    setLoadingLabels(true);
    getModelLabels(selectedModelId, labelQuery, 150)
      .then((res) => {
        if (active) setLabelsResult(res);
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoadingLabels(false);
      });
    return () => {
      active = false;
    };
  }, [selectedModelId, labelQuery]);

  return (
    <div className="expedition-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <EditorialMasthead
        eyebrow="The instruments behind the expedition"
        title="Models, methods & ethics"
        description="A transparent look at the tools, scientific sources and limits behind each observation."
        image="https://upload.wikimedia.org/wikipedia/commons/3/39/Expl2140_%289664132717%29.jpg"
        alt="Deep-sea coral ecosystem observed during a NOAA expedition"
        attribution="NOAA Photo Library · Public domain"
        attributionUrl="https://commons.wikimedia.org/wiki/File:Expl2140_(9664132717).jpg"
      />

      {error && (
        <div className="mt-6 rounded-xl border border-amber-400/40 bg-amber-950/30 p-4 text-sm text-amber-200">
          Backend note: {error}
        </div>
      )}

      {/* Runtime Environment */}
      {health && (
        <section className="mt-10 rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <Cpu className="h-5 w-5 text-[#64D8E8]" />
              <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
                Local Compute &amp; Capability Status
              </h2>
            </div>
            <span className="rounded-full border border-[#64D8E8]/35 bg-[#020B13] px-3 py-1 font-mono text-xs text-[#64D8E8]">
              Device: {health.device.toUpperCase()} · CUDA:{" "}
              {health.cuda_available ? "Available" : "Not detected (CPU default)"}
            </span>
          </div>
          <div className="mt-5 grid gap-4 text-sm text-[#EAF4F5]/80 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-4">
              <p className="text-xs uppercase tracking-wider text-[#64D8E8]">
                Gemini Generative AI
              </p>
              <p className="mt-1 font-medium">
                {health.capabilities.gemini_configured
                  ? `Configured (${health.capabilities.gemini_model})`
                  : "Not configured (Local query mode active)"}
              </p>
            </div>
            <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-4">
              <p className="text-xs uppercase tracking-wider text-[#64D8E8]">
                IUCN Red List API v4
              </p>
              <p className="mt-1 font-medium">
                {health.capabilities.iucn_configured
                  ? "API Token Configured"
                  : "Optional token not configured"}
              </p>
            </div>
            <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-4">
              <p className="text-xs uppercase tracking-wider text-[#64D8E8]">
                Upload Limits
              </p>
              <p className="mt-1 font-medium">
                Images ≤ {health.capabilities.max_upload_image_mb} MB · Video ≤{" "}
                {health.capabilities.max_upload_video_mb} MB
              </p>
            </div>
            <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/60 p-4">
              <p className="text-xs uppercase tracking-wider text-[#64D8E8]">
                Video Duration Cap
              </p>
              <p className="mt-1 font-medium">
                Default {health.capabilities.max_video_duration_seconds}s (Max{" "}
                {health.capabilities.hard_max_video_duration_seconds}s)
              </p>
            </div>
          </div>
        </section>
      )}

      {/* AI Model Cards */}
      <section className="mt-10 grid gap-6 lg:grid-cols-2">
        {(modelsData?.models || []).map((m) => (
          <article
            key={m.id}
            className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-6"
          >
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="font-mono text-xs uppercase tracking-wider text-[#64D8E8]">
                  {m.is_default ? "Primary Model" : "Experimental Pilot Model"} ·{" "}
                  {m.architecture}
                </span>
                <h2 className="mt-1 font-serif text-2xl font-semibold text-[#EAF4F5]">
                  {m.name}
                </h2>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  m.exists
                    ? "bg-emerald-950/60 text-emerald-300 border border-emerald-500/30"
                    : "bg-rose-950/60 text-rose-300 border border-rose-500/30"
                }`}
              >
                {m.exists ? "Weights Verified" : "Weights Missing"}
              </span>
            </div>

            <p className="mt-3 text-sm text-[#EAF4F5]/80">{m.role}</p>
            <div className="mt-4 space-y-2 text-xs text-[#EAF4F5]/70">
              <p>
                <strong className="text-[#EAF4F5]">Weight file:</strong>{" "}
                <span className="font-mono">models/{m.file_name}</span>
              </p>
              <p>
                <strong className="text-[#EAF4F5]">Source:</strong> {m.source}{" "}
                {m.source_url && (
                  <a
                    href={m.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="ml-1 inline-flex items-center gap-1 text-[#64D8E8] hover:underline"
                  >
                    Reference <ExternalLink className="h-3 w-3" />
                  </a>
                )}
              </p>
              <p className="rounded-lg border border-[#0A3145] bg-[#020B13]/60 p-3 leading-relaxed">
                <strong className="text-[#EAF4F5]">Scope &amp; Limitations:</strong>{" "}
                {m.limitations}
              </p>
            </div>
          </article>
        ))}
      </section>

      {/* Dynamic Model Labels Browser */}
      <section className="mt-10 rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
              Dynamic Model Class Explorer
            </h2>
            <p className="text-sm text-[#EAF4F5]/70">
              Labels are read from the selected weights or configured YOLO-World
              vocabulary. Higher taxonomic ranks and uncertain predictions are shown
              without inventing species names.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {[
              "automatic_marine_discovery",
              "general_marine_animals",
              "mbari_315k_yolov8",
              "marine_detection_v1",
            ].map((id) => (
              <button
                key={id}
                type="button"
                onClick={() => setSelectedModelId(id)}
                className={`rounded-full px-4 py-1.5 text-xs font-medium transition ${
                  selectedModelId === id
                    ? "bg-[#087E8B] text-[#EAF4F5]"
                    : "border border-[#0A3145] bg-[#020B13] text-[#EAF4F5]/75 hover:border-[#64D8E8]/40"
                }`}
              >
                {{
                  automatic_marine_discovery: "Automatic Marine",
                  general_marine_animals: "General Marine",
                  mbari_315k_yolov8: "Deep-Sea MBARI (499)",
                  marine_detection_v1: "Custom Pilot (2)",
                }[id]}
              </button>
            ))}
          </div>
        </div>

        <div className="relative mt-4">
          <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#64D8E8]/70" />
          <input
            type="text"
            value={labelQuery}
            onChange={(e) => setLabelQuery(e.target.value)}
            placeholder="Filter dynamic model class names (e.g., Octopus, Sole, Sebastolobus, detritus)..."
            className="w-full rounded-xl border border-[#0A3145] bg-[#020B13]/80 py-2.5 pl-10 pr-4 text-sm text-[#EAF4F5] placeholder:text-[#EAF4F5]/40 focus:border-[#64D8E8] focus:outline-none"
          />
        </div>

        <div className="mt-4">
          {loadingLabels ? (
            <p className="text-sm text-[#64D8E8]">
              Inspecting labels from selected model…
            </p>
          ) : labelsResult ? (
            <>
              <p className="mb-3 font-mono text-xs text-[#EAF4F5]/65">
                Showing {labelsResult.labels.length} of {labelsResult.matched_classes}{" "}
                matched classes ({labelsResult.total_classes} total in model)
              </p>
              <div className="flex max-h-64 flex-wrap gap-1.5 overflow-y-auto pr-2">
                {labelsResult.labels.map((lbl) => (
                  <span
                    key={lbl}
                    className="rounded-md border border-[#0A3145] bg-[#020B13]/80 px-2.5 py-1 font-mono text-xs text-[#EAF4F5]/85"
                  >
                    {lbl}
                  </span>
                ))}
              </div>
            </>
          ) : null}
        </div>
      </section>

      {/* Licensing, Data Sources & Security */}
      <section className="mt-10 grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/65 p-6">
          <div className="flex items-center gap-2.5 text-[#64D8E8]">
            <Database className="h-5 w-5" />
            <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
              Scientific Data Attribution
            </h2>
          </div>
          <ul className="mt-4 space-y-2.5 text-sm text-[#EAF4F5]/80">
            <li>
              <strong>FathomNet &amp; MBARI:</strong> Pretrained MBARI-315k-yolov8
              detector and pilot FathomNet imagery (CC-BY-NC-ND / FathomNet terms).
            </li>
            <li>
              <strong>WoRMS:</strong> World Register of Marine Species REST API for
              accepted names, AphiaIDs, hierarchy, and vernaculars.
            </li>
            <li>
              <strong>OBIS:</strong> Ocean Biodiversity Information System v3 API for
              geolocated historical marine occurrence records.
            </li>
            <li>
              <strong>FishBase &amp; IUCN Red List:</strong> Referenced via documented
              external integrations; missing API credentials never fabricate status.
            </li>
          </ul>
        </div>

        <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/65 p-6">
          <div className="flex items-center gap-2.5 text-[#64D8E8]">
            <Shield className="h-5 w-5" />
            <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
              Privacy &amp; Scientific Integrity
            </h2>
          </div>
          <ul className="mt-4 space-y-2.5 text-sm text-[#EAF4F5]/80">
            <li>
              Uploaded photos and videos stay on your local machine under{" "}
              <span className="font-mono">storage/</span> unless you explicitly allow
              sending media to Gemini.
            </li>
            <li>
              Enhanced CLAHE images are labelled as visual aids and never replace
              preserved raw imagery.
            </li>
            <li>
              OBIS map points reflect historical records, not the capture location of
              user-uploaded images.
            </li>
          </ul>
        </div>
      </section>
    </div>
  );
}
