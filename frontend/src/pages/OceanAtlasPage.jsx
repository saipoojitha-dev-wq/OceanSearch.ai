import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { MapContainer, TileLayer } from "react-leaflet";
import {
  AlertTriangle,
  BookOpen,
  Compass,
  ExternalLink,
  Filter,
  Globe2,
  Loader2,
  Maximize2,
  Search,
} from "lucide-react";
import EditorialMasthead from "../components/EditorialMasthead";
import MarkerClusterLayer from "../components/MarkerClusterLayer";
import { getDistribution, searchSpecies } from "../services/api";

const QUICK_ATLAS_TAXA = [
  { label: "Enteroctopus dofleini", taxonId: 342305 },
  { label: "Embassichthys bathybius", taxonId: 274378 },
  { label: "Strongylocentrotus fragilis", taxonId: 569742 },
  { label: "Vampyroteuthis infernalis", taxonId: 342240 },
  { label: "Mola mola", taxonId: 127405 },
];

export default function OceanAtlasPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") || "";
  const initialTaxonId = searchParams.get("taxon_id");

  const [query, setQuery] = useState(initialQuery || "Enteroctopus dofleini");
  const [candidates, setCandidates] = useState([]);
  const [selectedTaxonId, setSelectedTaxonId] = useState(
    initialTaxonId ? Number(initialTaxonId) : null
  );

  // Filters
  const [limit, setLimit] = useState(250);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [minDepth, setMinDepth] = useState("");
  const [maxDepth, setMaxDepth] = useState("");
  const [boundsTrigger, setBoundsTrigger] = useState(1);

  const [loading, setLoading] = useState(false);
  const [dist, setDist] = useState(null);
  const [error, setError] = useState(null);

  async function resolveAndLoad(searchTerm) {
    const clean = searchTerm.trim();
    if (!clean) return;
    setLoading(true);
    setError(null);
    try {
      const res = await searchSpecies(clean);
      setCandidates(res.results || []);
      if (res.results?.length > 0) {
        const chosen = res.results[0].taxon_id;
        setSelectedTaxonId(chosen);
        await fetchOccurrences(chosen);
      } else {
        setDist(null);
        setError(
          res.warning ||
            `Could not resolve '${clean}' in WoRMS. Try a scientific name.`
        );
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function fetchOccurrences(taxonId, customFilters = null) {
    if (!taxonId) return;
    setLoading(true);
    setError(null);
    try {
      const filters = customFilters || {
        limit,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        min_depth: minDepth !== "" ? Number(minDepth) : undefined,
        max_depth: maxDepth !== "" ? Number(maxDepth) : undefined,
      };
      const data = await getDistribution(taxonId, filters);
      setDist(data);
      setBoundsTrigger((c) => c + 1);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (initialTaxonId) {
      const tid = Number(initialTaxonId);
      setSelectedTaxonId(tid);
      fetchOccurrences(tid);
      if (initialQuery) setQuery(initialQuery);
    } else if (initialQuery) {
      setQuery(initialQuery);
      resolveAndLoad(initialQuery);
    } else {
      resolveAndLoad("Enteroctopus dofleini");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialTaxonId, initialQuery]);

  function handleSearchSubmit(e) {
    e.preventDefault();
    if (!query.trim()) return;
    setSearchParams({ q: query.trim() });
    resolveAndLoad(query);
  }

  function handleApplyFilters(e) {
    e.preventDefault();
    if (selectedTaxonId) {
      fetchOccurrences(selectedTaxonId);
    }
  }

  return (
    <div className="expedition-page atlas-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="atlas-masthead-row">
        <EditorialMasthead
          eyebrow="Species ranges, mapped from observations"
          title="Ocean Atlas"
          description="Explore historical occurrence records from the Ocean Biodiversity Information System."
          image="https://upload.wikimedia.org/wikipedia/commons/3/39/Expl2140_%289664132717%29.jpg"
          alt="A deep-sea coral garden with basket stars and other marine life"
          attribution="NOAA Photo Library · Public domain"
          attributionUrl="https://commons.wikimedia.org/wiki/File:Expl2140_(9664132717).jpg"
        />

        {dist && (
          <Link
            to={`/encyclopedia?taxon_id=${dist.taxon_id}&q=${encodeURIComponent(
              dist.scientific_name
            )}`}
            className="inline-flex items-center gap-2 self-start rounded-full border border-[#64D8E8]/40 bg-[#061826] px-4 py-2 text-xs font-semibold text-[#64D8E8] hover:bg-[#0A3145]"
          >
            <BookOpen className="h-4 w-4" />
            Open Species Dossier
          </Link>
        )}
      </div>

      {/* Mandatory Scientific Distinction Notice */}
      <div className="mt-6 flex items-start gap-3 rounded-xl border border-[#087E8B]/45 bg-[#061826]/85 p-4 text-xs leading-relaxed text-[#EAF4F5]/85">
        <Compass className="mt-0.5 h-4 w-4 shrink-0 text-[#64D8E8]" />
        <p>
          <strong className="text-[#64D8E8]">Scientific Distinction:</strong>{" "}
          {dist?.scientific_disclaimer ||
            "These points represent historical species occurrence records archived in OBIS. They do not show live animal tracking, do not represent the complete global species range, and do not indicate the geographical capture location of an uploaded photograph or video."}
        </p>
      </div>

      {/* Search + Quick Taxa */}
      <div className="mt-6 rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
        <form onSubmit={handleSearchSubmit} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#64D8E8]/75" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter scientific or common marine name (e.g., Embassichthys bathybius, Deepsea Sole)..."
              className="w-full rounded-xl border border-[#0A3145] bg-[#020B13]/85 py-3 pl-10 pr-4 text-sm text-[#EAF4F5] placeholder:text-[#EAF4F5]/40 focus:border-[#64D8E8] focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#087E8B] px-6 py-3 text-sm font-semibold text-[#EAF4F5] hover:bg-[#0A98A8] disabled:opacity-50"
          >
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Globe2 className="h-4 w-4" />
            )}
            Plot OBIS Records
          </button>
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
          <span className="text-[#EAF4F5]/60">Quick taxa:</span>
          {QUICK_ATLAS_TAXA.map((item) => (
            <button
              key={item.label}
              type="button"
              onClick={() => {
                setQuery(item.label);
                setSearchParams({ q: item.label });
                resolveAndLoad(item.label);
              }}
              className="rounded-full border border-[#0A3145] bg-[#020B13] px-3 py-1 italic text-[#EAF4F5]/80 hover:border-[#64D8E8] hover:text-[#64D8E8]"
            >
              {item.label}
            </button>
          ))}
        </div>

        {candidates.length > 1 && (
          <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-[#0A3145] pt-3 text-xs">
            <span className="text-[#64D8E8]">WoRMS Candidates:</span>
            {candidates.slice(0, 6).map((c) => (
              <button
                key={c.taxon_id}
                type="button"
                onClick={() => {
                  setSelectedTaxonId(c.taxon_id);
                  fetchOccurrences(c.taxon_id);
                }}
                className={`rounded-full px-3 py-1 transition ${
                  selectedTaxonId === c.taxon_id
                    ? "bg-[#087E8B] text-[#EAF4F5]"
                    : "border border-[#0A3145] bg-[#020B13] text-[#EAF4F5]/75 hover:border-[#64D8E8]"
                }`}
              >
                <span className="italic">{c.scientific_name}</span> ({c.rank})
              </button>
            ))}
          </div>
        )}
      </div>

      {error && (
        <div className="mt-6 flex items-start gap-3 rounded-xl border border-rose-400/40 bg-rose-950/35 p-4 text-sm text-rose-100">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" />
          <span>{error}</span>
        </div>
      )}

      {/* Map + Filter Sidebar */}
      <div className="mt-6 grid gap-6 lg:grid-cols-12">
        {/* Filters & Telemetry */}
        <aside className="space-y-5 lg:col-span-3">
          {dist && (
            <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
              <p className="font-mono text-[11px] uppercase tracking-wider text-[#64D8E8]">
                Active Taxon · AphiaID {dist.taxon_id}
              </p>
              <h2 className="mt-1 font-serif text-2xl font-semibold italic text-[#EAF4F5]">
                {dist.scientific_name}
              </h2>
              {dist.common_name && (
                <p className="text-xs text-[#EAF4F5]/70">{dist.common_name}</p>
              )}

              <dl className="mt-4 space-y-2 border-t border-[#0A3145] pt-3 text-xs">
                <div className="flex justify-between">
                  <dt className="text-[#EAF4F5]/65">OBIS Total Available</dt>
                  <dd className="font-mono text-[#EAF4F5]">
                    {dist.total_available.toLocaleString()}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#EAF4F5]/65">Retrieved Batch</dt>
                  <dd className="font-mono text-[#EAF4F5]">{dist.retrieved_count}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#EAF4F5]/65">Plotted Valid Coords</dt>
                  <dd className="font-mono text-[#64D8E8]">{dist.plotted_count}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#EAF4F5]/65">Excluded Invalid</dt>
                  <dd className="font-mono text-[#EAF4F5]/70">
                    {dist.excluded_invalid_count}
                  </dd>
                </div>
              </dl>

              {dist.plotted_count > 0 && (
                <button
                  type="button"
                  onClick={() => setBoundsTrigger((c) => c + 1)}
                  className="mt-4 flex w-full items-center justify-center gap-2 rounded-full border border-[#64D8E8]/40 bg-[#020B13] px-4 py-2 text-xs font-semibold text-[#64D8E8] hover:bg-[#0A3145]"
                >
                  <Maximize2 className="h-3.5 w-3.5" />
                  Zoom to Observation Extent
                </button>
              )}
            </div>
          )}

          {/* Filters */}
          <form
            onSubmit={handleApplyFilters}
            className="space-y-3 rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5 text-xs"
          >
            <div className="flex items-center gap-2 text-sm font-semibold text-[#EAF4F5]">
              <Filter className="h-4 w-4 text-[#64D8E8]" />
              Occurrence Filters
            </div>
            <div>
              <label className="block text-[#EAF4F5]/70">Record Limit</label>
              <select
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-3 py-2 text-[#EAF4F5]"
              >
                <option value={100}>100 records</option>
                <option value={250}>250 records</option>
                <option value={500}>500 records</option>
              </select>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[#EAF4F5]/70">Start Date</label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2 py-1.5 text-[#EAF4F5]"
                />
              </div>
              <div>
                <label className="block text-[#EAF4F5]/70">End Date</label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2 py-1.5 text-[#EAF4F5]"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-[#EAF4F5]/70">Min Depth (m)</label>
                <input
                  type="number"
                  min="0"
                  value={minDepth}
                  onChange={(e) => setMinDepth(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2 py-1.5 text-[#EAF4F5]"
                />
              </div>
              <div>
                <label className="block text-[#EAF4F5]/70">Max Depth (m)</label>
                <input
                  type="number"
                  min="0"
                  value={maxDepth}
                  onChange={(e) => setMaxDepth(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#0A3145] bg-[#020B13] px-2 py-1.5 text-[#EAF4F5]"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={!selectedTaxonId || loading}
              className="w-full rounded-full bg-[#087E8B] py-2 font-semibold text-[#EAF4F5] hover:bg-[#0A98A8] disabled:opacity-50"
            >
              Apply Atlas Filters
            </button>
          </form>
        </aside>

        {/* Interactive Leaflet Map */}
        <section className="lg:col-span-9">
          <div className="relative overflow-hidden rounded-2xl border border-[#0A3145] bg-[#03111C] shadow-2xl">
            {loading && (
              <div className="absolute inset-0 z-[500] flex items-center justify-center bg-[#020B13]/65 backdrop-blur-xs">
                <div className="flex items-center gap-2.5 rounded-full border border-[#64D8E8]/40 bg-[#061826] px-5 py-2.5 text-sm text-[#64D8E8]">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Querying OBIS spatial records…
                </div>
              </div>
            )}

            <div className="h-[560px] w-full">
              <MapContainer
                center={[20, -135]}
                zoom={2}
                minZoom={2}
                scrollWheelZoom
                className="ocean-leaflet-container h-full w-full"
              >
                <TileLayer
                  attribution='&copy; <a href="https://www.esri.com/">Esri</a>, GEBCO, NOAA, National Geographic, DeLorme, HERE'
                  url="https://server.arcgisonline.com/ArcGIS/rest/services/Ocean/World_Ocean_Base/MapServer/tile/{z}/{y}/{x}"
                />
                {dist?.records && (
                  <MarkerClusterLayer
                    records={dist.records}
                    boundsTrigger={boundsTrigger}
                  />
                )}
              </MapContainer>
            </div>
          </div>

          {dist?.warning && (
            <div className="mt-4 rounded-xl border border-amber-400/35 bg-amber-950/30 p-4 text-xs text-amber-100">
              {dist.warning}
            </div>
          )}

          {dist?.references?.length > 0 && (
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-[#EAF4F5]/65">
              <div className="flex flex-wrap gap-2">
                {dist.references.map((ref) => (
                  <a
                    key={ref.name}
                    href={ref.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-full border border-[#0A3145] bg-[#061826] px-3 py-1 text-[#64D8E8] hover:border-[#64D8E8]"
                  >
                    {ref.name}
                    <ExternalLink className="h-3 w-3" />
                  </a>
                ))}
              </div>
              <span className="font-mono">
                {dist.cached ? "Cached" : "Live"} ·{" "}
                {new Date(dist.retrieved_at).toLocaleString()}
              </span>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
