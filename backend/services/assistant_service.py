"""Marine AI Assistant with grounded RAG (Gemini SDK + non-generative local fallback)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from backend.config import Settings
from backend.database.repository import OceanRepository
from backend.schemas.chat import ChatMessageRequest, ChatMessageResponse, CitationItem
from backend.services.file_manager import FileManager
from backend.services.species_service import SpeciesService


class MarineAssistantService:
    """Answers grounded marine biology and observation questions without fabrication."""

    def __init__(
        self,
        settings: Settings,
        repository: OceanRepository,
        file_manager: FileManager,
        species_service: SpeciesService,
    ) -> None:
        self.settings = settings
        self.repo = repository
        self.files = file_manager
        self.species = species_service

    def _load_context(self, req: ChatMessageRequest) -> Tuple[Optional[dict], Optional[dict]]:
        analysis = (
            self.repo.get_analysis(req.analysis_id) if req.analysis_id else None
        )
        journal = (
            self.repo.get_journal_entry(req.journal_entry_id)
            if req.journal_entry_id
            else None
        )
        return analysis, journal

    def _extract_taxon_queries(
        self, analysis: Optional[dict], journal: Optional[dict]
    ) -> List[str]:
        queries: List[str] = []
        if analysis:
            res = analysis["result"]
            items = (
                res.get("grouped_counts", [])
                if analysis["kind"] == "image"
                else res.get("categories", [])
            )
            for item in items:
                q = item.get("taxon_query") or item.get("scientific_name")
                if q and q not in queries:
                    queries.append(q)
        if journal:
            for item in journal.get("organisms") or []:
                q = item.get("taxon_query") or item.get("scientific_name")
                if q and q not in queries:
                    queries.append(q)
        return queries[:4]

    def _retrieve_scientific_facts(
        self, queries: List[str]
    ) -> Tuple[List[Dict[str, Any]], List[CitationItem]]:
        facts: List[Dict[str, Any]] = []
        citations: List[CitationItem] = []

        for q in queries:
            try:
                search_res = self.species.search(q)
                if not search_res.results:
                    continue
                top = search_res.results[0]
                detail = self.species.get_detail(top.taxon_id)
                if not detail:
                    continue
                facts.append(
                    {
                        "taxon_id": detail.taxon_id,
                        "scientific_name": detail.accepted_scientific_name,
                        "common_name": detail.primary_common_name,
                        "rank": detail.rank,
                        "habitat": detail.habitat,
                        "behaviour": detail.behaviour,
                        "geographical_distribution": detail.geographical_distribution,
                        "conservation_status": detail.conservation.status_label,
                        "threats": detail.environmental_threats,
                    }
                )
                citations.append(
                    CitationItem(
                        kind="scientific_source",
                        label=f"WoRMS / OBIS — {detail.accepted_scientific_name}",
                        detail=f"AphiaID {detail.taxon_id}; {detail.conservation.status_label}",
                        url=f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={detail.taxon_id}",
                    )
                )
            except Exception:
                continue

        return facts, citations

    def _build_local_citations(
        self, analysis: Optional[dict], journal: Optional[dict]
    ) -> List[CitationItem]:
        citations: List[CitationItem] = []
        if analysis:
            res = analysis["result"]
            citations.append(
                CitationItem(
                    kind="observation",
                    label=f"Local {analysis['kind'].title()} Analysis ({analysis['model_name']})",
                    detail=f"Confidence threshold {analysis['confidence_threshold']:.0%}",
                )
            )
            if analysis["kind"] == "video":
                for obs in (res.get("timeline") or [])[:5]:
                    citations.append(
                        CitationItem(
                            kind="timestamp",
                            label=f"{obs['timestamp_formatted']} — {obs.get('common_name') or obs['raw_label']}",
                            detail=f"Conf {obs['confidence']:.0%}"
                            + (f", Track #{obs['track_id']}" if obs.get("track_id") is not None else ""),
                        )
                    )
        elif journal:
            citations.append(
                CitationItem(
                    kind="observation",
                    label=f"Field Journal Entry: {journal['title']}",
                    detail=f"Recorded {journal['created_at'][:10]}",
                )
            )
        return citations

    def _answer_locally(
        self,
        question: str,
        analysis: Optional[dict],
        journal: Optional[dict],
        sci_facts: List[Dict[str, Any]],
        citations: List[CitationItem],
    ) -> ChatMessageResponse:
        q_low = question.lower().strip()

        if not analysis and not journal:
            return ChatMessageResponse(
                answer=(
                    "No photograph, video analysis, or journal entry is currently selected. "
                    "Analyze an underwater image or video first so I can inspect the stored detections, "
                    "timestamps, and linked scientific dossiers."
                ),
                mode="local_deterministic_non_generative",
                mode_label="Local Observation-Query Mode (Non-Generative)",
                citations=citations,
                retrieved_species=[f["scientific_name"] for f in sci_facts],
                disclaimer=(
                    "Local deterministic query mode (no GEMINI_API_KEY configured or local mode selected). "
                    "Answers strictly from stored detections and retrieved WoRMS/OBIS records."
                ),
            )

        res = analysis["result"] if analysis else None
        kind = analysis["kind"] if analysis else journal["entry_type"]
        items = (
            res.get("grouped_counts", [])
            if analysis and kind == "image"
            else res.get("categories", [])
            if analysis and kind == "video"
            else (journal.get("organisms") or [])
        )
        bio_items = [it for it in items if it.get("is_biological", True)]
        timeline = (
            res.get("timeline", [])
            if analysis and kind == "video"
            else (journal.get("video_timestamps") or [])
            if journal
            else []
        )

        # 1. Timestamp lookup ("at 00:12" or "at 12s")
        ts_match = re.search(r"(\d{1,2}):(\d{2})|(\d+(?:\.\d+)?)\s*(?:s|sec|seconds)\b", q_low)
        if ("what happened" in q_low or "at " in q_low) and ts_match and timeline:
            if ts_match.group(1) is not None:
                target_sec = int(ts_match.group(1)) * 60 + int(ts_match.group(2))
            else:
                target_sec = float(ts_match.group(3))
            nearby = [
                obs for obs in timeline if abs(float(obs.get("timestamp_sec", 0)) - target_sec) <= 2.5
            ]
            if nearby:
                lines = [
                    f"• {o['timestamp_formatted']}: {o.get('common_name') or o['raw_label']} "
                    f"({o['confidence']:.0%}"
                    + (f", Track #{o['track_id']}" if o.get("track_id") is not None else "")
                    + f") — {o.get('description', '')}"
                    for o in nearby
                ]
                answer = (
                    f"Recorded observations near {int(target_sec // 60):02d}:{int(target_sec % 60):02d}:\n"
                    + "\n".join(lines)
                )
            else:
                answer = (
                    f"No new observation snapshot or appearance event was recorded within ±2.5s of "
                    f"{int(target_sec // 60):02d}:{int(target_sec % 60):02d} in the sampled timeline. "
                    "Note that video analysis samples frames at the configured interval rather than every raw frame."
                )
        # 2. "When did X first appear?"
        elif ("when" in q_low or "first appear" in q_low or "timestamp" in q_low) and timeline:
            matched = [
                obs
                for obs in timeline
                if any(
                    tok in f"{obs.get('common_name', '')} {obs.get('scientific_name', '')} {obs.get('raw_label', '')}".lower()
                    for tok in re.findall(r"[a-z]{3,}", q_low)
                    if tok not in {"when", "did", "the", "first", "appear", "timestamp", "what", "was", "seen"}
                )
            ]
            if matched:
                first = matched[0]
                answer = (
                    f"{first.get('common_name') or first['raw_label']} "
                    f"({first.get('scientific_name') or first['raw_label']}) first appeared at "
                    f"{first['timestamp_formatted']} ({first['confidence']:.0%} confidence"
                    + (f", Track #{first['track_id']}" if first.get("track_id") is not None else "")
                    + ")."
                )
            else:
                answer = (
                    "No matching taxon from your question appeared in the recorded video timeline. "
                    f"Recorded timeline observations cover: {', '.join({o.get('common_name') or o['raw_label'] for o in timeline})}."
                )
        # 3. Highest confidence
        elif "highest confidence" in q_low or "most confident" in q_low:
            if not items:
                answer = "No organisms were detected above the confidence threshold in this media."
            else:
                best = max(items, key=lambda x: float(x.get("max_confidence", x.get("confidence", 0))))
                best_conf = float(best.get("max_confidence", best.get("confidence", 0)))
                name = best.get("common_name") or best.get("scientific_name") or best.get("raw_label")
                answer = (
                    f"The highest-confidence detection is {name} "
                    f"({best.get('scientific_name') or best.get('raw_label')}, "
                    f"rank: {best.get('taxonomic_rank', 'unknown').replace('_', ' ')}) "
                    f"at {best_conf:.1%} confidence."
                )
        # 4. How many different marine animal types?
        elif "how many" in q_low and ("type" in q_low or "species" in q_low or "animal" in q_low):
            if not bio_items:
                answer = "0 supported biological marine organism types were confidently detected."
            else:
                labels = [
                    f"{it.get('common_name') or it.get('raw_label')} ({it.get('taxonomic_rank', 'unknown').replace('_', ' ')})"
                    for it in bio_items
                ]
                answer = (
                    f"Detected {len(bio_items)} distinct recognized biological label(s): "
                    + ", ".join(labels)
                    + ". Note that some labels represent genus or higher taxonomic groups rather than confirmed species."
                )
        # 5. Habitat / Endangered / Threats
        elif any(k in q_low for k in ["habitat", "endangered", "threat", "conservation", "iucn", "distribution"]):
            if not sci_facts:
                answer = (
                    "Scientific habitat and conservation details could not be retrieved for the detected labels "
                    "(either no species/genus taxon was detected or scientific registries were unreachable)."
                )
            else:
                parts = []
                for f in sci_facts:
                    parts.append(
                        f"**{f.get('common_name') or f['scientific_name']}** (*{f['scientific_name']}*, WoRMS AphiaID {f['taxon_id']}):\n"
                        f"- Habitat & Distribution: {f['habitat']} {f['geographical_distribution']}\n"
                        f"- Conservation Status: {f['conservation_status']}\n"
                        f"- Environmental Threats: {f['threats']}"
                    )
                answer = "\n\n".join(parts)
        # 6. Summary or What animals appeared
        elif any(k in q_low for k in ["what animal", "what species", "summarise", "summarize", "summary", "appeared", "detected"]):
            if not items:
                answer = (
                    res.get("status_message")
                    if res and res.get("status_message")
                    else "No supported organisms were confidently detected in this observation."
                )
            else:
                lines = []
                for it in items:
                    name = it.get("common_name") or it.get("raw_label")
                    sci = f" ({it['scientific_name']})" if it.get("scientific_name") else ""
                    cnt = (
                        f"{it.get('estimated_track_count')} est. track(s), {it.get('per_frame_detections')} frame hits"
                        if it.get("estimated_track_count") is not None
                        else f"{it.get('count', 1)} detection(s)"
                    )
                    conf = float(it.get("max_confidence", it.get("confidence", 0)))
                    lines.append(
                        f"• {name}{sci} [{it.get('taxonomic_rank', 'unknown').replace('_', ' ')}] — {cnt}, max confidence {conf:.1%}"
                    )
                header = (
                    res.get("observation_summary")
                    if res and res.get("observation_summary")
                    else res.get("status_message")
                    if res and res.get("status_message")
                    else f"Observation summary for '{journal['title']}':"
                )
                ts_note = (
                    f"\nKey timeline timestamps: "
                    + "; ".join(f"{o['timestamp_formatted']} ({o.get('common_name') or o['raw_label']})" for o in timeline[:6])
                    if timeline
                    else ""
                )
                answer = f"{header}\n\n" + "\n".join(lines) + ts_note
        else:
            # Check if user asked about an organism not detected
            answer = (
                "Local deterministic query mode can summarize detected organisms, confidence scores, "
                "video timestamps, or retrieve WoRMS/OBIS habitat and IUCN conservation metadata for detected taxa. "
                "Your specific question could not be fully inferred from stored detection metadata alone; "
                "try asking 'What animals appeared?', 'Which species had the highest confidence?', "
                "'What is the habitat?', or configure GEMINI_API_KEY in .env for generative Q&A."
            )

        return ChatMessageResponse(
            answer=answer,
            mode="local_deterministic_non_generative",
            mode_label="Local Observation-Query Mode (Non-Generative)",
            citations=citations,
            retrieved_species=[f["scientific_name"] for f in sci_facts],
            context_summary={
                "analysis_id": analysis["id"] if analysis else None,
                "journal_entry_id": journal["id"] if journal else None,
                "detected_labels_count": len(items),
                "timeline_events_count": len(timeline),
            },
            disclaimer=(
                "Non-generative local observation query mode. Responses are constructed strictly "
                "from stored YOLO/ByteTrack results and retrieved scientific registry records."
            ),
        )

    def _collect_media_paths_if_consented(
        self, req: ChatMessageRequest, analysis: Optional[dict], journal: Optional[dict]
    ) -> List[Path]:
        if not req.allow_external_media_upload:
            return []
        paths: List[Path] = []
        if analysis:
            if analysis["kind"] == "image":
                p = self.files.resolve_storage_path(analysis["original_rel_path"])
                if p.is_file():
                    paths.append(p)
            else:
                for snap_url in (analysis["result"].get("snapshots") or [])[:4]:
                    rel = snap_url.lstrip("/").removeprefix("storage/")
                    p = self.files.resolve_storage_path(rel)
                    if p.is_file():
                        paths.append(p)
        elif journal:
            if journal.get("original_media_path") and journal["entry_type"] == "photo":
                p = self.files.resolve_storage_path(journal["original_media_path"])
                if p.is_file():
                    paths.append(p)
            for snap in (journal.get("snapshots") or [])[:4]:
                rel = snap.lstrip("/").removeprefix("storage/")
                p = self.files.resolve_storage_path(rel)
                if p.is_file():
                    paths.append(p)
        return paths

    def answer_question(self, req: ChatMessageRequest) -> ChatMessageResponse:
        """Answer a question using Gemini (with explicit media consent) or local query mode."""
        analysis, journal = self._load_context(req)
        taxon_queries = self._extract_taxon_queries(analysis, journal)
        sci_facts, sci_citations = self._retrieve_scientific_facts(taxon_queries)
        local_citations = self._build_local_citations(analysis, journal)
        all_citations = local_citations + sci_citations

        use_gemini = bool(self.settings.gemini_api_key) and not req.prefer_local_mode
        if not use_gemini:
            return self._answer_locally(req.question, analysis, journal, sci_facts, all_citations)

        # Keep footage claims evidence-based while allowing general knowledge answers.
        evidence_lines: List[str] = []
        if analysis:
            res = analysis["result"]
            evidence_lines.append(
                f"ANALYSIS RECORD ({analysis['kind'].upper()}): model={analysis['model_name']}, "
                f"confidence_threshold={analysis['confidence_threshold']}"
            )
            if analysis["kind"] == "image":
                evidence_lines.append(f"Status: {res.get('status_message')}")
                for g in res.get("grouped_counts", []):
                    evidence_lines.append(
                        f"- {g.get('common_name') or g['raw_label']} (sci={g.get('scientific_name')}, "
                        f"rank={g['taxonomic_rank']}, count={g['count']}, max_conf={g['max_confidence']:.2%}, "
                        f"uncertain_count={g['uncertain_detections']})"
                    )
            else:
                evidence_lines.append(f"Duration={res.get('duration_sec')}s, Summary={res.get('observation_summary')}")
                evidence_lines.append(f"Counting methodology: {res.get('counting_methodology')}")
                for c in res.get("categories", []):
                    evidence_lines.append(
                        f"- {c.get('common_name') or c['raw_label']} (sci={c.get('scientific_name')}, "
                        f"rank={c['taxonomic_rank']}, per_frame_hits={c['per_frame_detections']}, "
                        f"est_tracks={c['estimated_track_count']}, max_conf={c['max_confidence']:.2%})"
                    )
                for obs in (res.get("timeline") or [])[:30]:
                    evidence_lines.append(
                        f"  * [{obs['timestamp_formatted']}] {obs.get('common_name') or obs['raw_label']} "
                        f"(track={obs.get('track_id')}, conf={obs['confidence']:.0%}): {obs['description']}"
                    )
        elif journal:
            evidence_lines.append(f"FIELD JOURNAL ENTRY: {journal['title']} ({journal['entry_type']})")
            evidence_lines.append(f"Summary: {journal.get('ai_summary')}")
            evidence_lines.append(f"Notes: {journal.get('personal_notes')}")

        if sci_facts:
            evidence_lines.append("RETRIEVED SCIENTIFIC SOURCES (WoRMS / OBIS / IUCN / Wikipedia):")
            for f in sci_facts:
                evidence_lines.append(
                    f"- {f['scientific_name']} (AphiaID {f['taxon_id']}): Habitat={f['habitat']} | "
                    f"Distribution={f['geographical_distribution']} | Conservation={f['conservation_status']} | Threats={f['threats']}"
                )

        media_paths = self._collect_media_paths_if_consented(req, analysis, journal)
        has_media_available = bool(analysis or (journal and (journal.get("original_media_path") or journal.get("snapshots"))))

        system_instruction = (
            "You are the OceanSearch.ai Marine Exploration Scientific Assistant. "
            "Answer general-knowledge questions across topics when asked. For questions about the selected image, "
            "video, journal entry, or observed species, distinguish general background from claims about this user's "
            "data: base footage-specific claims only on the provided detection evidence, timestamps, user-consented "
            "imagery (if attached), and retrieved scientific records. Always cite observation timestamps (MM:SS) "
            "when discussing video events, preserve taxonomic uncertainty (never name a species if only a genus or "
            "family was detected), and never fabricate unseen events or imply that general knowledge came from the "
            "image/video. If the provided evidence cannot answer a footage-specific question, say so clearly."
        )

        try:
            from google import genai
            from PIL import Image as PILImage

            client = genai.Client(api_key=self.settings.gemini_api_key)
            contents: List[Any] = [
                system_instruction
                + "\n\nEVIDENCE CONTEXT:\n"
                + ("\n".join(evidence_lines) if evidence_lines else "No analysis loaded.")
            ]
            for turn in req.history[-6:]:
                contents.append(f"{turn.role.upper()}: {turn.content}")
            contents.append(f"USER QUESTION: {req.question}")

            for p in media_paths:
                try:
                    with PILImage.open(p) as im:
                        contents.append(im.copy())
                except Exception:
                    continue

            resp = client.models.generate_content(
                model=self.settings.gemini_model,
                contents=contents,
            )
            answer_text = (resp.text or "").strip() or "No response text returned by Gemini."

            return ChatMessageResponse(
                answer=answer_text,
                mode="gemini_generative",
                mode_label=f"Gemini Generative AI ({self.settings.gemini_model})",
                model_used=self.settings.gemini_model,
                external_media_shared=bool(media_paths),
                requires_media_consent=has_media_available and not req.allow_external_media_upload,
                citations=all_citations,
                retrieved_species=[f["scientific_name"] for f in sci_facts],
                context_summary={
                    "analysis_id": analysis["id"] if analysis else None,
                    "journal_entry_id": journal["id"] if journal else None,
                    "media_frames_attached": len(media_paths),
                },
                disclaimer=(
                    "Generative AI synthesis grounded in local detection outputs and retrieved WoRMS/OBIS records. "
                    + (
                        "User-consented media frames were transmitted to Google Gemini."
                        if media_paths
                        else "No user media pixels were sent externally (metadata-only grounding)."
                    )
                ),
            )
        except Exception as exc:
            fallback = self._answer_locally(req.question, analysis, journal, sci_facts, all_citations)
            fallback.answer = (
                f"[Gemini API unavailable: {exc}. Falling back to local non-generative mode.]\n\n"
                + fallback.answer
            )
            return fallback
