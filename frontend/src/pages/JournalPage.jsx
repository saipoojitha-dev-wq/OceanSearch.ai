import React, { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bookmark,
  BookOpen,
  Calendar,
  Edit3,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Globe2,
  Loader2,
  NotebookPen,
  Plus,
  Save,
  Search,
  Trash2,
} from "lucide-react";
import MarinePhoto from "../components/MarinePhoto";
import {
  createJournalEntry,
  deleteJournalEntry,
  getJournalCsvUrl,
  getJournalReportUrl,
  listJournalEntries,
  resolveMediaUrl,
  updateJournalEntry,
} from "../services/api";

export default function JournalPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const targetEntryId = searchParams.get("entry");

  const [entries, setEntries] = useState([]);
  const [selectedId, setSelectedId] = useState(targetEntryId || null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Filters
  const [search, setSearch] = useState("");
  const [speciesFilter, setSpeciesFilter] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);

  // Edit state
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [editLocation, setEditLocation] = useState("");
  const [editDepth, setEditDepth] = useState("");
  const [editTemp, setEditTemp] = useState("");
  const [saving, setSaving] = useState(false);

  // Delete confirmation
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);

  // New manual field note modal
  const [newOpen, setNewOpen] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newNotes, setNewNotes] = useState("");
  const [newLocation, setNewLocation] = useState("");
  const [newDepth, setNewDepth] = useState("");
  const [newTemp, setNewTemp] = useState("");

  async function fetchEntries(keepSelection = true) {
    setLoading(true);
    setError(null);
    try {
      const res = await listJournalEntries({
        search: search || undefined,
        species: speciesFilter || undefined,
        date_from: dateFrom || undefined,
        bookmarked_only: bookmarkedOnly,
      });
      const list = res.entries || [];
      setEntries(list);
      if (targetEntryId && list.some((e) => e.id === targetEntryId)) {
        setSelectedId(targetEntryId);
      } else if (!keepSelection || !list.some((e) => e.id === selectedId)) {
        setSelectedId(list[0]?.id || null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchEntries();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bookmarkedOnly]);

  const activeEntry = entries.find((e) => e.id === selectedId) || null;

  useEffect(() => {
    if (activeEntry) {
      setEditTitle(activeEntry.title || "");
      setEditNotes(activeEntry.personal_notes || "");
      setEditLocation(activeEntry.observation_location || "");
      setEditDepth(
        activeEntry.observation_depth_m !== null &&
          activeEntry.observation_depth_m !== undefined
          ? String(activeEntry.observation_depth_m)
          : ""
      );
      setEditTemp(
        activeEntry.water_temp_c !== null && activeEntry.water_temp_c !== undefined
          ? String(activeEntry.water_temp_c)
          : ""
      );
      setEditing(false);
      setConfirmDeleteId(null);
    }
  }, [activeEntry?.id]);

  async function handleFilterSubmit(e) {
    e.preventDefault();
    await fetchEntries(false);
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!activeEntry) return;
    setSaving(true);
    setError(null);
    try {
      const updated = await updateJournalEntry(activeEntry.id, {
        title: editTitle.trim(),
        personal_notes: editNotes,
        observation_location: editLocation.trim() || null,
        observation_depth_m: editDepth !== "" ? Number(editDepth) : null,
        water_temp_c: editTemp !== "" ? Number(editTemp) : null,
      });
      setEntries((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
      setEditing(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function handleToggleBookmark(entry) {
    try {
      const updated = await updateJournalEntry(entry.id, {
        bookmarked: !entry.bookmarked,
      });
      setEntries((prev) => prev.map((it) => (it.id === updated.id ? updated : it)));
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeleteConfirmed(id) {
    try {
      await deleteJournalEntry(id);
      const next = entries.filter((e) => e.id !== id);
      setEntries(next);
      setConfirmDeleteId(null);
      setSelectedId(next[0]?.id || null);
      if (targetEntryId === id) setSearchParams({});
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleCreateManualNote(e) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await createJournalEntry({
        title: newTitle.trim(),
        entry_type: "field_note",
        personal_notes: newNotes.trim(),
        observation_location: newLocation.trim() || null,
        observation_depth_m: newDepth !== "" ? Number(newDepth) : null,
        water_temp_c: newTemp !== "" ? Number(newTemp) : null,
      });
      setEntries((prev) => [created, ...prev]);
      setSelectedId(created.id);
      setNewOpen(false);
      setNewTitle("");
      setNewNotes("");
      setNewLocation("");
      setNewDepth("");
      setNewTemp("");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="journal-page relative z-10 mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <div className="journal-heading grid gap-6 md:grid-cols-[1fr_auto] md:items-center">
        <div className="max-w-3xl">
          <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[#64D8E8]">
            Expedition notebook · Naturalist folio
          </p>
          <h1 className="mt-2 font-serif text-4xl font-semibold text-[#EAF4F5] sm:text-5xl">
            Field Journal
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#EAF4F5]/75 sm:text-base">
            A living notebook for the places, species and moments encountered
            below the surface.
          </p>
        </div>

        <div className="journal-heading-tools">
          <MarinePhoto
            src="https://upload.wikimedia.org/wikipedia/commons/6/6e/Chelonia_mydas_is_going_for_the_air_edit.jpg"
            alt="Green sea turtle rising through clear ocean water"
            attribution="Brocken Inaglory · CC BY-SA 3.0"
            attributionUrl="https://commons.wikimedia.org/wiki/File:Chelonia_mydas_is_going_for_the_air_edit.jpg"
            aspectClass="aspect-[16/8]"
            className="journal-header-photo"
          />
          <button
            type="button"
            onClick={() => setNewOpen(true)}
            className="journal-new-entry inline-flex items-center gap-2 rounded-full bg-[#F3EBDD] px-5 py-2.5 text-xs font-semibold text-[#1A252C] shadow-lg transition hover:bg-[#E6DAC5]"
          >
            <Plus className="h-4 w-4" />
            New Field Note
          </button>
        </div>
      </div>

      {error && (
        <div className="mt-6 rounded-xl border border-rose-400/40 bg-rose-950/35 p-4 text-sm text-rose-100">
          {error}
        </div>
      )}

      <div className="mt-8 grid gap-8 lg:grid-cols-12">
        {/* Left: Search, Filter & Entry Index */}
        <aside className="space-y-4 lg:col-span-4">
          <form
            onSubmit={handleFilterSubmit}
            className="space-y-3 rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-4 text-xs"
          >
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#64D8E8]/70" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search title, notes, or species..."
                className="w-full rounded-xl border border-[#0A3145] bg-[#020B13] py-2 pl-9 pr-3 text-[#EAF4F5]"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                value={speciesFilter}
                onChange={(e) => setSpeciesFilter(e.target.value)}
                placeholder="Species filter..."
                className="rounded-lg border border-[#0A3145] bg-[#020B13] px-3 py-1.5 text-[#EAF4F5]"
              />
              <input
                type="date"
                aria-label="Filter from date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="rounded-lg border border-[#0A3145] bg-[#020B13] px-2.5 py-1.5 text-[#EAF4F5]"
              />
            </div>
            <div className="flex items-center justify-between pt-1">
              <label className="flex cursor-pointer items-center gap-2 text-[#EAF4F5]/80">
                <input
                  type="checkbox"
                  checked={bookmarkedOnly}
                  onChange={(e) => setBookmarkedOnly(e.target.checked)}
                  className="accent-[#64D8E8]"
                />
                Bookmarked only
              </label>
              <button
                type="submit"
                className="rounded-full bg-[#087E8B] px-4 py-1.5 font-semibold text-[#EAF4F5] hover:bg-[#0A98A8]"
              >
                Filter
              </button>
            </div>
          </form>

          <div className="space-y-2.5">
            {loading ? (
              <div className="flex items-center gap-2 rounded-2xl border border-[#0A3145] bg-[#061826]/60 p-6 text-sm text-[#64D8E8]">
                <Loader2 className="h-4 w-4 animate-spin" />
                Loading expedition logbook…
              </div>
            ) : entries.length === 0 ? (
              <div className="rounded-2xl border border-[#0A3145] bg-[#061826]/55 p-6 text-center text-sm text-[#EAF4F5]/75">
                <NotebookPen className="mx-auto h-8 w-8 text-[#64D8E8]/50" />
                <p className="mt-3 font-serif text-xl text-[#EAF4F5]">
                  Your Field Journal is Empty
                </p>
                <p className="mt-1.5 text-xs text-[#EAF4F5]/65">
                  Analyze an underwater photo or video and select “Save to Journal”,
                  or create a manual field note above.
                </p>
              </div>
            ) : (
              entries.map((entry) => {
                const isSelected = entry.id === selectedId;
                return (
                  <button
                    key={entry.id}
                    type="button"
                    onClick={() => setSelectedId(entry.id)}
                    className={`w-full rounded-2xl border p-4 text-left transition ${
                      isSelected
                        ? "border-[#F3EBDD] bg-[#F3EBDD] text-[#1A252C] shadow-xl"
                        : "border-[#0A3145] bg-[#061826]/70 text-[#EAF4F5] hover:border-[#087E8B]"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span
                        className={`font-mono text-[10px] uppercase tracking-wider ${
                          isSelected ? "text-[#087E8B]" : "text-[#64D8E8]"
                        }`}
                      >
                        {entry.entry_type.replace("_", " ")} ·{" "}
                        {new Date(entry.created_at).toLocaleDateString()}
                      </span>
                      {entry.bookmarked && (
                        <Bookmark
                          className={`h-3.5 w-3.5 fill-current ${
                            isSelected ? "text-[#087E8B]" : "text-[#64D8E8]"
                          }`}
                        />
                      )}
                    </div>
                    <h3 className="mt-1 font-serif text-lg font-semibold leading-snug">
                      {entry.title}
                    </h3>
                    <p
                      className={`mt-1 line-clamp-1 text-xs ${
                        isSelected ? "text-[#463B2F]" : "text-[#EAF4F5]/65"
                      }`}
                    >
                      {entry.organisms?.length
                        ? `${entry.organisms.length} taxon group(s) recorded`
                        : entry.personal_notes || "Field observation"}
                    </p>
                  </button>
                );
              })
            )}
          </div>
        </aside>

        {/* Right: Parchment Naturalist Folio */}
        <section className="lg:col-span-8">
          {!activeEntry ? (
            <div className="journal-parchment flex min-h-[460px] flex-col items-center justify-center rounded-2xl border border-[#CBBBA0] p-10 text-center">
              <NotebookPen className="h-10 w-10 text-[#087E8B]" />
              <h2 className="mt-4 font-serif text-3xl font-semibold text-[#1A252C]">
                Select or Record an Expedition Entry
              </h2>
              <p className="mt-2 max-w-md text-sm text-[#463B2F]">
                Real AI discoveries saved from Photo Explorer and Video Explorer
                appear here as archival expedition pages ready for PDF &amp; CSV export.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                <Link
                  to="/photo-explorer"
                  className="rounded-full bg-[#061826] px-5 py-2.5 text-xs font-semibold text-[#F3EBDD]"
                >
                  Open Photo Explorer
                </Link>
                <Link
                  to="/video-explorer"
                  className="rounded-full border border-[#061826] px-5 py-2.5 text-xs font-semibold text-[#061826]"
                >
                  Open Video Explorer
                </Link>
              </div>
            </div>
          ) : (
            <article className="journal-parchment overflow-hidden rounded-2xl border border-[#CBBBA0] p-6 shadow-2xl sm:p-9">
              {/* Top Bar: Folio Metadata + Actions */}
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#CBBBA0] pb-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-[#087E8B]">
                    <span>Folio #{activeEntry.id.slice(0, 8)}</span>
                    <span>·</span>
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3 w-3" />
                      {new Date(activeEntry.created_at).toLocaleString()}
                    </span>
                  </div>
                  <h2 className="mt-2 font-serif text-3xl font-semibold text-[#1A252C] sm:text-4xl">
                    {activeEntry.title}
                  </h2>
                  <p className="mt-1 font-serif text-base italic text-[#5A4E3F]">
                    {activeEntry.model_used
                      ? `Recorded using ${activeEntry.model_used}`
                      : "Manual Naturalist Observation"}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleToggleBookmark(activeEntry)}
                    title={activeEntry.bookmarked ? "Remove bookmark" : "Bookmark discovery"}
                    className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                      activeEntry.bookmarked
                        ? "border-[#087E8B] bg-[#087E8B] text-white"
                        : "border-[#B8A78B] bg-[#FAF5EB] text-[#1A252C]"
                    }`}
                  >
                    <Bookmark className="h-3.5 w-3.5" />
                    {activeEntry.bookmarked ? "Bookmarked" : "Bookmark"}
                  </button>

                  <a
                    href={getJournalReportUrl(activeEntry.id)}
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#061826] px-3.5 py-1.5 text-xs font-semibold text-[#F3EBDD] hover:bg-[#0A3145]"
                  >
                    <FileText className="h-3.5 w-3.5" />
                    PDF Report
                  </a>

                  <a
                    href={getJournalCsvUrl(activeEntry.id)}
                    className="inline-flex items-center gap-1.5 rounded-full border border-[#061826] bg-[#FAF5EB] px-3.5 py-1.5 text-xs font-semibold text-[#061826] hover:bg-[#E6DAC5]"
                  >
                    <FileSpreadsheet className="h-3.5 w-3.5" />
                    CSV
                  </a>

                  <button
                    type="button"
                    onClick={() => setEditing((v) => !v)}
                    className="inline-flex items-center gap-1 rounded-full border border-[#B8A78B] bg-[#FAF5EB] px-3 py-1.5 text-xs font-medium text-[#1A252C]"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    {editing ? "Close Edit" : "Edit"}
                  </button>

                  <button
                    type="button"
                    onClick={() => setConfirmDeleteId(activeEntry.id)}
                    className="inline-flex items-center gap-1 rounded-full border border-rose-700/30 bg-rose-900/10 px-3 py-1.5 text-xs font-medium text-rose-900 hover:bg-rose-900/20"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Delete
                  </button>
                </div>
              </div>

              {/* Delete confirmation banner */}
              {confirmDeleteId === activeEntry.id && (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-700/40 bg-rose-100/80 p-4 text-xs text-rose-950">
                  <span>
                    Permanently remove <strong>{activeEntry.title}</strong> from your
                    SQLite journal?
                  </span>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteId(null)}
                      className="rounded-full border border-rose-900/30 px-3 py-1 font-medium"
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteConfirmed(activeEntry.id)}
                      className="rounded-full bg-rose-800 px-4 py-1 font-semibold text-white"
                    >
                      Confirm Delete
                    </button>
                  </div>
                </div>
              )}

              {/* Edit Form */}
              {editing && (
                <form
                  onSubmit={handleSaveEdit}
                  className="mt-5 space-y-3 rounded-xl border border-[#CBBBA0] bg-[#FAF5EB] p-4 text-xs"
                >
                  <div>
                    <label className="font-semibold uppercase text-[#463B2F]">
                      Title
                    </label>
                    <input
                      type="text"
                      required
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-white px-3 py-2 text-sm text-[#1A252C]"
                    />
                  </div>
                  <div>
                    <label className="font-semibold uppercase text-[#463B2F]">
                      Personal Field Notes
                    </label>
                    <textarea
                      rows={3}
                      value={editNotes}
                      onChange={(e) => setEditNotes(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-[#CBBBA0] bg-white px-3 py-2 text-sm text-[#1A252C]"
                    />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-3">
                    <input
                      type="text"
                      placeholder="Location (only if known)"
                      value={editLocation}
                      onChange={(e) => setEditLocation(e.target.value)}
                      className="rounded-lg border border-[#CBBBA0] bg-white px-3 py-2 text-[#1A252C]"
                    />
                    <input
                      type="number"
                      step="0.1"
                      placeholder="Depth (m)"
                      value={editDepth}
                      onChange={(e) => setEditDepth(e.target.value)}
                      className="rounded-lg border border-[#CBBBA0] bg-white px-3 py-2 text-[#1A252C]"
                    />
                    <input
                      type="number"
                      step="0.1"
                      placeholder="Water Temp (°C)"
                      value={editTemp}
                      onChange={(e) => setEditTemp(e.target.value)}
                      className="rounded-lg border border-[#CBBBA0] bg-white px-3 py-2 text-[#1A252C]"
                    />
                  </div>
                  <div className="flex justify-end">
                    <button
                      type="submit"
                      disabled={saving}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#061826] px-5 py-2 font-semibold text-[#F3EBDD]"
                    >
                      <Save className="h-3.5 w-3.5" />
                      {saving ? "Saving…" : "Save Changes"}
                    </button>
                  </div>
                </form>
              )}

              {/* Verified Environmental Metadata */}
              <div className="mt-5 grid gap-3 rounded-xl border border-[#D4C5AA] bg-[#FAF5EB]/80 p-4 text-xs sm:grid-cols-3">
                <div>
                  <span className="block font-mono uppercase text-[#5A4E3F]">
                    Observation Location
                  </span>
                  <span className="mt-0.5 block font-semibold text-[#1A252C]">
                    {activeEntry.observation_location || "Not recorded"}
                  </span>
                </div>
                <div>
                  <span className="block font-mono uppercase text-[#5A4E3F]">
                    Depth
                  </span>
                  <span className="mt-0.5 block font-semibold text-[#1A252C]">
                    {activeEntry.observation_depth_m !== null &&
                    activeEntry.observation_depth_m !== undefined
                      ? `${activeEntry.observation_depth_m} m`
                      : "Not recorded"}
                  </span>
                </div>
                <div>
                  <span className="block font-mono uppercase text-[#5A4E3F]">
                    Water Temperature
                  </span>
                  <span className="mt-0.5 block font-semibold text-[#1A252C]">
                    {activeEntry.water_temp_c !== null &&
                    activeEntry.water_temp_c !== undefined
                      ? `${activeEntry.water_temp_c} °C`
                      : "Not recorded"}
                  </span>
                </div>
              </div>

              {/* Photographic Evidence or Video Snapshots */}
              {(activeEntry.original_media_url || activeEntry.annotated_media_url) &&
                activeEntry.entry_type === "photo" && (
                  <div className="mt-6 grid gap-4 md:grid-cols-2">
                    {activeEntry.original_media_url && (
                      <figure className="overflow-hidden rounded-xl border border-[#CBBBA0] bg-[#1A252C]">
                        <img
                          src={resolveMediaUrl(activeEntry.original_media_url)}
                          alt="Original underwater observation"
                          className="max-h-72 w-full object-contain"
                        />
                        <figcaption className="bg-[#FAF5EB] px-3 py-1.5 text-center font-mono text-[11px] text-[#463B2F]">
                          Original Specimen Image
                        </figcaption>
                      </figure>
                    )}
                    {activeEntry.annotated_media_url && (
                      <figure className="overflow-hidden rounded-xl border border-[#CBBBA0] bg-[#1A252C]">
                        <img
                          src={resolveMediaUrl(activeEntry.annotated_media_url)}
                          alt="AI annotated observation"
                          className="max-h-72 w-full object-contain"
                        />
                        <figcaption className="bg-[#FAF5EB] px-3 py-1.5 text-center font-mono text-[11px] text-[#087E8B]">
                          AI Annotated Detections
                        </figcaption>
                      </figure>
                    )}
                  </div>
                )}

              {activeEntry.snapshots?.length > 0 && (
                <div className="mt-6">
                  <h3 className="font-serif text-xl font-semibold text-[#1A252C]">
                    Extracted Video Snapshots
                  </h3>
                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                    {activeEntry.snapshots.slice(0, 8).map((snap, idx) => (
                      <img
                        key={idx}
                        src={resolveMediaUrl(snap)}
                        alt={`Video observation snapshot ${idx + 1}`}
                        className="aspect-video w-full rounded-lg border border-[#CBBBA0] object-cover"
                      />
                    ))}
                  </div>
                </div>
              )}

              {/* Identified Organisms */}
              {activeEntry.organisms?.length > 0 && (
                <div className="mt-6">
                  <h3 className="font-serif text-2xl font-semibold text-[#1A252C]">
                    Identified Marine Organisms
                  </h3>
                  <div className="mt-3 space-y-2.5">
                    {activeEntry.organisms.map((org, idx) => {
                      const queryTarget =
                        org.taxon_query || org.scientific_name || org.raw_label;
                      const conf =
                        org.max_confidence ?? org.confidence ?? null;
                      return (
                        <div
                          key={idx}
                          className="flex flex-col justify-between gap-2 rounded-xl border border-[#D4C5AA] bg-[#FAF5EB]/85 p-3.5 sm:flex-row sm:items-center"
                        >
                          <div>
                            <p className="font-serif text-lg font-semibold text-[#1A252C]">
                              {org.common_name || org.scientific_name || org.raw_label}
                              {org.scientific_name && (
                                <span className="ml-2 text-sm font-normal italic text-[#463B2F]">
                                  ({org.scientific_name})
                                </span>
                              )}
                            </p>
                            <p className="font-mono text-[11px] text-[#5A4E3F]">
                              Rank: {(org.taxonomic_rank || "unknown").replace(/_/g, " ")}{" "}
                              ·{" "}
                              {org.estimated_track_count !== undefined
                                ? `${org.estimated_track_count} est. track(s), ${org.per_frame_detections} frame hit(s)`
                                : `Count: ${org.count ?? 1}`}
                              {conf !== null &&
                                ` · Max conf: ${(Number(conf) * 100).toFixed(1)}%`}
                            </p>
                          </div>

                          {queryTarget && (
                            <div className="flex gap-2 text-xs">
                              <Link
                                to={`/encyclopedia?q=${encodeURIComponent(queryTarget)}`}
                                className="inline-flex items-center gap-1 rounded-full border border-[#B8A78B] bg-white px-3 py-1 text-[#1A252C] hover:border-[#087E8B]"
                              >
                                <BookOpen className="h-3 w-3 text-[#087E8B]" />
                                Encyclopedia
                              </Link>
                              <Link
                                to={`/atlas?q=${encodeURIComponent(queryTarget)}`}
                                className="inline-flex items-center gap-1 rounded-full bg-[#061826] px-3 py-1 text-[#F3EBDD]"
                              >
                                <Globe2 className="h-3 w-3 text-[#64D8E8]" />
                                Atlas
                              </Link>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Video Timestamps */}
              {activeEntry.video_timestamps?.length > 0 && (
                <div className="mt-6">
                  <h3 className="font-serif text-2xl font-semibold text-[#1A252C]">
                    Recorded Video Timestamps
                  </h3>
                  <div className="mt-2 max-h-56 space-y-1.5 overflow-y-auto pr-1 text-xs">
                    {activeEntry.video_timestamps.map((obs, idx) => (
                      <div
                        key={idx}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#D4C5AA] bg-[#FAF5EB] px-3 py-2"
                      >
                        <span>
                          <strong className="font-mono text-[#087E8B]">
                            {obs.timestamp_formatted}
                          </strong>{" "}
                          — {obs.common_name || obs.raw_label}
                          {obs.track_id !== null && obs.track_id !== undefined
                            ? ` (Track #${obs.track_id})`
                            : ""}
                        </span>
                        <span className="font-mono text-[#5A4E3F]">
                          {(Number(obs.confidence || 0) * 100).toFixed(0)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Summary & Personal Notes */}
              <div className="mt-6 grid gap-5 border-t border-[#CBBBA0] pt-5 md:grid-cols-2">
                <div>
                  <h3 className="font-serif text-xl font-semibold text-[#1A252C]">
                    Observation Summary
                  </h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#3D352B]">
                    {activeEntry.ai_summary || "No automated summary recorded."}
                  </p>
                </div>
                <div>
                  <h3 className="font-serif text-xl font-semibold text-[#1A252C]">
                    Naturalist Notes
                  </h3>
                  <p className="mt-1.5 whitespace-pre-wrap text-sm leading-relaxed text-[#3D352B]">
                    {activeEntry.personal_notes ||
                      "No personal field notes added yet. Click Edit to annotate."}
                  </p>
                </div>
              </div>

              {/* References */}
              {activeEntry.scientific_references?.length > 0 && (
                <div className="mt-6 border-t border-[#CBBBA0] pt-4 text-xs text-[#5A4E3F]">
                  <span className="font-semibold uppercase tracking-wider">
                    Scientific References:
                  </span>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {activeEntry.scientific_references.map((ref, idx) => (
                      <a
                        key={idx}
                        href={ref.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-full border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-1 text-[#087E8B] hover:underline"
                      >
                        {ref.name}
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    ))}
                  </div>
                </div>
              )}
            </article>
          )}
        </section>
      </div>

      {/* Create Manual Field Note Modal */}
      {newOpen && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 flex items-center justify-center bg-[#020B13]/80 p-4 backdrop-blur-sm"
        >
          <form
            onSubmit={handleCreateManualNote}
            className="journal-parchment w-full max-w-lg rounded-2xl border border-[#CBBBA0] p-6 shadow-2xl"
          >
            <h2 className="font-serif text-2xl font-semibold text-[#1A252C]">
              Record Manual Field Observation
            </h2>
            <div className="mt-4 space-y-3 text-sm">
              <input
                type="text"
                required
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Expedition observation title..."
                className="w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
              />
              <textarea
                rows={4}
                required
                value={newNotes}
                onChange={(e) => setNewNotes(e.target.value)}
                placeholder="Write field notes, substrate conditions, behaviour..."
                className="w-full rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-[#1A252C]"
              />
              <div className="grid gap-3 sm:grid-cols-3">
                <input
                  type="text"
                  value={newLocation}
                  onChange={(e) => setNewLocation(e.target.value)}
                  placeholder="Location (optional)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
                <input
                  type="number"
                  step="0.1"
                  value={newDepth}
                  onChange={(e) => setNewDepth(e.target.value)}
                  placeholder="Depth (m)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
                <input
                  type="number"
                  step="0.1"
                  value={newTemp}
                  onChange={(e) => setNewTemp(e.target.value)}
                  placeholder="Temp (°C)"
                  className="rounded-lg border border-[#CBBBA0] bg-[#FAF5EB] px-3 py-2 text-xs text-[#1A252C]"
                />
              </div>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setNewOpen(false)}
                className="rounded-full border border-[#B8A78B] px-4 py-2 text-xs font-medium text-[#463B2F]"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="rounded-full bg-[#061826] px-5 py-2 text-xs font-semibold text-[#F3EBDD]"
              >
                {saving ? "Saving…" : "Save Entry"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
