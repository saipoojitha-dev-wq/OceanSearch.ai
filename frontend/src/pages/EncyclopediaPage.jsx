import React, { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  ExternalLink,
  Filter,
  Globe2,
  Loader2,
  Search,
  ShieldAlert,
} from "lucide-react";
import EditorialMasthead from "../components/EditorialMasthead";
import { getSpeciesDetail, searchSpecies } from "../services/api";

const FEATURED_QUERIES = [
  "Enteroctopus dofleini",
  "Embassichthys bathybius",
  "Strongylocentrotus fragilis",
  "Microstomus pacificus",
  "Vampyroteuthis infernalis",
  "Aurelia aurita",
  "Mola mola",
];

export default function EncyclopediaPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") || "";
  const initialTaxonId = searchParams.get("taxon_id");

  const [query, setQuery] = useState(initialQuery);
  const [rankFilter, setRankFilter] = useState("all");
  const [searchState, setSearchState] = useState({
    loading: false,
    data: null,
    error: null,
  });
  const [detailState, setDetailState] = useState({
    loading: false,
    data: null,
    error: null,
  });

  async function runSearch(term, autoOpenFirst = false) {
    const clean = term.trim();
    if (!clean) return;
    setSearchState({ loading: true, data: null, error: null });
    try {
      const res = await searchSpecies(clean);
      setSearchState({ loading: false, data: res, error: null });
      if (autoOpenFirst && res.results?.length > 0) {
        loadDetail(res.results[0].taxon_id);
      }
    } catch (err) {
      setSearchState({ loading: false, data: null, error: err.message });
    }
  }

  async function loadDetail(taxonId) {
    setDetailState({ loading: true, data: null, error: null });
    try {
      const detail = await getSpeciesDetail(taxonId);
      setDetailState({ loading: false, data: detail, error: null });
    } catch (err) {
      setDetailState({ loading: false, data: null, error: err.message });
    }
  }

  useEffect(() => {
    if (initialTaxonId) {
      loadDetail(Number(initialTaxonId));
    }
    if (initialQuery) {
      setQuery(initialQuery);
      runSearch(initialQuery, !initialTaxonId);
    } else if (!initialTaxonId) {
      // Load default featured specimen without inventing offline data
      runSearch("Enteroctopus dofleini", true);
      setQuery("Enteroctopus dofleini");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialQuery, initialTaxonId]);

  const filteredResults = useMemo(() => {
    const items = searchState.data?.results || [];
    if (rankFilter === "all") return items;
    return items.filter(
      (item) => (item.rank || "").toLowerCase() === rankFilter.toLowerCase()
    );
  }, [searchState.data, rankFilter]);

  const availableRanks = useMemo(() => {
    const set = new Set(
      (searchState.data?.results || []).map((r) => r.rank).filter(Boolean)
    );
    return Array.from(set);
  }, [searchState.data]);

  function handleSubmit(e) {
    e.preventDefault();
    if (!query.trim()) return;
    setSearchParams({ q: query.trim() });
    runSearch(query, true);
  }

  const detail = detailState.data;

  return (
    <div className="expedition-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <EditorialMasthead
        eyebrow="An illustrated register of marine life"
        title="Marine Encyclopedia"
        description="Meet the species behind each encounter, grounded in open scientific records."
        image="https://upload.wikimedia.org/wikipedia/commons/6/6e/Chelonia_mydas_is_going_for_the_air_edit.jpg"
        alt="Green sea turtle ascending through tropical water"
        attribution="Brocken Inaglory · CC BY-SA 3.0"
        attributionUrl="https://commons.wikimedia.org/wiki/File:Chelonia_mydas_is_going_for_the_air_edit.jpg"
      />

      {/* Search & Taxonomic Filter Bar */}
      <div className="mt-8 rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
        <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3.5 h-4 w-4 text-[#64D8E8]/75" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search common or scientific name (e.g., Enteroctopus dofleini, Deepsea Sole, Sea Urchin)..."
              className="w-full rounded-xl border border-[#0A3145] bg-[#020B13]/85 py-3 pl-10 pr-4 text-sm text-[#EAF4F5] placeholder:text-[#EAF4F5]/40 focus:border-[#64D8E8] focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={searchState.loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#087E8B] px-6 py-3 text-sm font-semibold text-[#EAF4F5] transition hover:bg-[#0A98A8] disabled:opacity-50"
          >
            {searchState.loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <BookOpen className="h-4 w-4" />
            )}
            Search Registry
          </button>
        </form>

        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
          <span className="text-[#EAF4F5]/60">Expedition Specimens:</span>
          {FEATURED_QUERIES.map((sp) => (
            <button
              key={sp}
              type="button"
              onClick={() => {
                setQuery(sp);
                setSearchParams({ q: sp });
                runSearch(sp, true);
              }}
              className="rounded-full border border-[#0A3145] bg-[#020B13] px-3 py-1 italic text-[#EAF4F5]/80 transition hover:border-[#64D8E8] hover:text-[#64D8E8]"
            >
              {sp}
            </button>
          ))}
        </div>
      </div>

      {/* Main Split View: Search Hits + Museum Dossier */}
      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left: WoRMS Search Hits */}
        <aside className="space-y-4 lg:col-span-4">
          <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/70 p-4">
            <div className="flex items-center justify-between gap-2 border-b border-[#0A3145] pb-3">
              <h2 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                Taxonomic Matches
              </h2>
              {availableRanks.length > 0 && (
                <div className="flex items-center gap-1.5 text-xs">
                  <Filter className="h-3.5 w-3.5 text-[#64D8E8]" />
                  <select
                    aria-label="Filter by taxonomic rank"
                    value={rankFilter}
                    onChange={(e) => setRankFilter(e.target.value)}
                    className="rounded-lg border border-[#0A3145] bg-[#020B13] px-2 py-1 text-xs text-[#EAF4F5]"
                  >
                    <option value="all">All ranks</option>
                    {availableRanks.map((r) => (
                      <option key={r} value={r}>
                        {r}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {searchState.error && (
              <div className="mt-4 rounded-xl border border-rose-400/40 bg-rose-950/30 p-3 text-xs text-rose-100">
                {searchState.error}
              </div>
            )}

            {searchState.data?.warning && (
              <div className="mt-4 rounded-xl border border-amber-400/30 bg-amber-950/25 p-3 text-xs text-amber-100">
                {searchState.data.warning}
              </div>
            )}

            {searchState.loading ? (
              <div className="flex items-center gap-2 py-10 text-sm text-[#64D8E8]">
                <Loader2 className="h-4 w-4 animate-spin" />
                Querying WoRMS registry…
              </div>
            ) : (
              <div className="mt-3 max-h-[540px] space-y-2 overflow-y-auto pr-1">
                {filteredResults.map((item) => {
                  const selected = detail?.taxon_id === item.taxon_id;
                  return (
                    <button
                      key={item.taxon_id}
                      type="button"
                      onClick={() => loadDetail(item.taxon_id)}
                      className={`w-full rounded-xl border p-3 text-left transition ${
                        selected
                          ? "border-[#64D8E8] bg-[#0A3145]/75"
                          : "border-[#0A3145] bg-[#020B13]/65 hover:border-[#087E8B]"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="font-serif text-lg font-semibold italic text-[#EAF4F5]">
                          {item.scientific_name}
                        </p>
                        <span className="shrink-0 rounded-full border border-[#087E8B]/40 bg-[#087E8B]/15 px-2 py-0.5 font-mono text-[10px] uppercase text-[#64D8E8]">
                          {item.rank || "Taxon"}
                        </span>
                      </div>
                      {item.authority && (
                        <p className="text-xs text-[#EAF4F5]/65">{item.authority}</p>
                      )}
                      {item.classification_summary && (
                        <p className="mt-1 truncate text-[11px] text-[#EAF4F5]/55">
                          {item.classification_summary}
                        </p>
                      )}
                      <p className="mt-1.5 font-mono text-[10px] text-[#64D8E8]/80">
                        AphiaID: {item.taxon_id} · {item.status || "recorded"}
                      </p>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </aside>

        {/* Right: Detailed Natural History Specimen Dossier */}
        <section className="lg:col-span-8">
          {detailState.loading && (
            <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[#0A3145] bg-[#061826]/55 p-10 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-[#64D8E8]" />
              <p className="mt-3 text-sm text-[#EAF4F5]/80">
                Assembling taxonomic dossier from WoRMS, OBIS &amp; open registries…
              </p>
            </div>
          )}

          {detailState.error && (
            <div className="rounded-2xl border border-rose-400/40 bg-rose-950/35 p-6 text-sm text-rose-100">
              <AlertTriangle className="mb-2 h-5 w-5 text-rose-300" />
              {detailState.error}
            </div>
          )}

          {!detailState.loading && !detail && !detailState.error && (
            <div className="flex min-h-[420px] flex-col items-center justify-center rounded-2xl border border-[#0A3145] bg-[#061826]/40 p-10 text-center">
              <BookOpen className="h-10 w-10 text-[#64D8E8]/50" />
              <p className="mt-3 font-serif text-2xl text-[#EAF4F5]">
                Select a Taxon to Inspect
              </p>
            </div>
          )}

          {detail && !detailState.loading && (
            <article className="overflow-hidden rounded-2xl border border-[#0A3145] bg-[#061826]/75 shadow-2xl">
              {/* Header Image & Title */}
              <div className="grid gap-6 border-b border-[#0A3145] p-6 md:grid-cols-12">
                <div className="md:col-span-5">
                  {detail.image?.url ? (
                    <figure className="relative overflow-hidden rounded-xl border border-[#0A3145] bg-[#020B13]">
                      <img
                        src={detail.image.url}
                        alt={detail.accepted_scientific_name}
                        className="aspect-[4/3] w-full object-cover"
                      />
                      <figcaption className="border-t border-[#0A3145] bg-[#020B13]/90 px-3 py-2 text-[11px] text-[#EAF4F5]/75">
                        <span className="block font-medium text-[#EAF4F5]">
                          {detail.image.license || "Licensed image"}
                        </span>
                        <span className="line-clamp-1">
                          {detail.image.attribution}
                        </span>
                        {detail.image.source_url && (
                          <a
                            href={detail.image.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="mt-0.5 inline-flex items-center gap-1 text-[#64D8E8] hover:underline"
                          >
                            Source &amp; License <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </figcaption>
                    </figure>
                  ) : (
                    <div className="flex aspect-[4/3] flex-col items-center justify-center rounded-xl border border-[#0A3145] bg-[radial-gradient(ellipse_at_center,rgba(10,49,69,0.65),#020B13)] p-4 text-center">
                      <BookOpen className="h-8 w-8 text-[#64D8E8]/45" />
                      <p className="mt-2 font-serif text-lg italic text-[#EAF4F5]/75">
                        {detail.accepted_scientific_name}
                      </p>
                      <p className="mt-1 text-xs text-[#EAF4F5]/50">
                        Licensed image unavailable
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex flex-col justify-between md:col-span-7">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full border border-[#64D8E8]/40 bg-[#0A3145] px-3 py-0.5 font-mono text-xs uppercase text-[#64D8E8]">
                        {detail.rank || "Taxon"} · AphiaID {detail.taxon_id}
                      </span>
                      {detail.taxonomic_status && (
                        <span className="rounded-full border border-emerald-500/30 bg-emerald-950/50 px-2.5 py-0.5 text-xs text-emerald-200">
                          {detail.taxonomic_status}
                        </span>
                      )}
                    </div>

                    <h2 className="mt-3 font-serif text-3xl font-semibold text-[#EAF4F5] sm:text-4xl">
                      {detail.primary_common_name || detail.accepted_scientific_name}
                    </h2>
                    <p className="mt-1 font-serif text-xl italic text-[#64D8E8]">
                      {detail.accepted_scientific_name}{" "}
                      {detail.authority && (
                        <span className="not-italic text-sm text-[#EAF4F5]/70">
                          {detail.authority}
                        </span>
                      )}
                    </p>

                    {detail.common_names.length > 0 && (
                      <p className="mt-3 text-xs text-[#EAF4F5]/75">
                        <strong className="text-[#EAF4F5]">Common names:</strong>{" "}
                        {detail.common_names.join(" · ")}
                      </p>
                    )}
                  </div>

                  <div className="mt-5 flex flex-wrap gap-3">
                    <Link
                      to={`/atlas?taxon_id=${detail.taxon_id}&q=${encodeURIComponent(
                        detail.accepted_scientific_name
                      )}`}
                      className="inline-flex items-center gap-2 rounded-full bg-[#087E8B] px-5 py-2.5 text-xs font-semibold text-[#EAF4F5] transition hover:bg-[#0A98A8]"
                    >
                      <Globe2 className="h-4 w-4" />
                      View Ocean Atlas Occurrences
                      {detail.obis_occurrence_count !== null &&
                        ` (${detail.obis_occurrence_count.toLocaleString()})`}
                    </Link>
                  </div>
                </div>
              </div>

              {/* Taxonomic Classification Lineage */}
              <div className="border-b border-[#0A3145] bg-[#020B13]/45 px-6 py-4">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#64D8E8]">
                  Scientific Classification (WoRMS)
                </p>
                <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4 lg:grid-cols-7">
                  {["Kingdom", "Phylum", "Class", "Order", "Family", "Genus", "Species"].map(
                    (rankName) => (
                      <div
                        key={rankName}
                        className="rounded-lg border border-[#0A3145] bg-[#061826]/70 px-3 py-2"
                      >
                        <span className="block text-[10px] uppercase text-[#EAF4F5]/55">
                          {rankName}
                        </span>
                        <span className="mt-0.5 block font-medium text-[#EAF4F5]">
                          {detail.classification?.[rankName] || "—"}
                        </span>
                      </div>
                    )
                  )}
                </div>
              </div>

              {/* Ecological & Conservation Body */}
              <div className="space-y-6 p-6 text-sm leading-relaxed">
                <div className="grid gap-6 md:grid-cols-2">
                  <div>
                    <h3 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                      Habitat &amp; Bathymetry
                    </h3>
                    <p className="mt-2 text-[#EAF4F5]/80">{detail.habitat}</p>
                  </div>
                  <div>
                    <h3 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                      Geographical Distribution
                    </h3>
                    <p className="mt-2 text-[#EAF4F5]/80">
                      {detail.geographical_distribution}
                    </p>
                  </div>
                  <div>
                    <h3 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                      Behaviour &amp; Summary
                    </h3>
                    <p className="mt-2 text-[#EAF4F5]/80">{detail.behaviour}</p>
                  </div>
                </div>

                {/* Conservation Status */}
                <div className="rounded-xl border border-[#0A3145] bg-[#020B13]/65 p-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="flex items-center gap-2 font-serif text-xl font-semibold text-[#EAF4F5]">
                      <ShieldAlert className="h-5 w-5 text-[#64D8E8]" />
                      Conservation Status (IUCN Red List)
                    </h3>
                    <span className="rounded-full border border-[#0A3145] bg-[#061826] px-3 py-1 font-mono text-xs text-[#64D8E8]">
                      {detail.conservation.status_label}
                    </span>
                  </div>
                  <div className="mt-3 grid gap-3 text-xs text-[#EAF4F5]/75 sm:grid-cols-3">
                    <p>
                      <strong>Assessment Date:</strong>{" "}
                      {detail.conservation.assessment_date || "Information unavailable"}
                    </p>
                    <p>
                      <strong>Population Trend:</strong>{" "}
                      {detail.conservation.population_trend || "Information unavailable"}
                    </p>
                    <p>
                      <strong>Environmental Threats:</strong>{" "}
                      {detail.environmental_threats}
                    </p>
                  </div>
                  <p className="mt-3 text-[11px] text-amber-200/80">
                    {detail.conservation.note}
                  </p>
                </div>

                {/* Interesting Facts */}
                {detail.interesting_facts?.length > 0 && (
                  <div>
                    <h3 className="font-serif text-xl font-semibold text-[#EAF4F5]">
                      Verified Registry Notes
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[#EAF4F5]/80">
                      {detail.interesting_facts.map((fact, idx) => (
                        <li key={idx}>{fact}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* References & Retrieval Metadata */}
                <div className="border-t border-[#0A3145] pt-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#EAF4F5]/60">
                    <span>
                      Scientific References ({detail.cached ? "Cached" : "Live"})
                    </span>
                    <span className="font-mono">
                      Retrieved: {new Date(detail.retrieved_at).toLocaleString()}
                    </span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {detail.references.map((ref) => (
                      <a
                        key={ref.name}
                        href={ref.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1.5 rounded-full border border-[#0A3145] bg-[#020B13] px-3 py-1.5 text-xs text-[#64D8E8] hover:border-[#64D8E8]"
                      >
                        {ref.name}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                </div>
              </div>
            </article>
          )}
        </section>
      </div>
    </div>
  );
}
