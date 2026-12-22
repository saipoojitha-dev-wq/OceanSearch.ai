"""PDF and CSV marine observation report generators for Field Journal entries."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.config import Settings
from backend.services.file_manager import FileManager


class ReportService:
    """Builds scientific PDF observation reports and CSV exports from Field Journal entries."""

    def __init__(self, settings: Settings, file_manager: FileManager) -> None:
        self.settings = settings
        self.files = file_manager

    def _safe_reportlab_image(
        self, rel_path: Optional[str], max_width: float = 3.1 * inch, max_height: float = 2.3 * inch
    ) -> Optional[RLImage]:
        if not rel_path:
            return None
        try:
            abs_path = self.files.resolve_storage_path(rel_path)
            if not abs_path.is_file():
                return None
            from PIL import Image as PILImage

            with PILImage.open(abs_path) as im:
                w, h = im.size
            if w <= 0 or h <= 0:
                return None
            scale = min(max_width / w, max_height / h)
            return RLImage(str(abs_path), width=w * scale, height=h * scale)
        except Exception:
            return None

    def generate_pdf_bytes(self, entry: Dict[str, Any]) -> bytes:
        """Render a structured scientific observation PDF report into memory."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            leftMargin=0.65 * inch,
            rightMargin=0.65 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
            title=f"OceanSearch.ai Report - {entry['title']}",
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "OceanTitle",
            parent=styles["Heading1"],
            fontSize=20,
            textColor=colors.HexColor("#061826"),
            spaceAfter=4,
        )
        subtitle_style = ParagraphStyle(
            "OceanSubtitle",
            parent=styles["Normal"],
            fontSize=9.5,
            textColor=colors.HexColor("#087E8B"),
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "OceanSection",
            parent=styles["Heading2"],
            fontSize=13,
            textColor=colors.HexColor("#0A3145"),
            spaceBefore=12,
            spaceAfter=6,
        )
        body_style = ParagraphStyle(
            "OceanBody",
            parent=styles["Normal"],
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#1A252C"),
        )

        story: List[Any] = [
            Paragraph("OceanSearch.ai — Marine Observation Dossier", subtitle_style),
            Paragraph(entry["title"], title_style),
            Paragraph(
                f"Entry ID: {entry['id']}  |  Type: {entry['entry_type'].upper()}  |  "
                f"Recorded: {entry['created_at'][:19].replace('T', ' ')} UTC",
                body_style,
            ),
            Spacer(1, 10),
        ]

        # Metadata table
        meta_rows = [
            ["AI Model Used", entry.get("model_used") or "Manual field observation"],
            [
                "Observation Location",
                entry.get("observation_location") or "Not recorded by source/user",
            ],
            [
                "Depth",
                f"{entry['observation_depth_m']} m"
                if entry.get("observation_depth_m") is not None
                else "Not recorded",
            ],
            [
                "Water Temperature",
                f"{entry['water_temp_c']} °C"
                if entry.get("water_temp_c") is not None
                else "Not recorded",
            ],
        ]
        meta_tbl = Table(meta_rows, colWidths=[1.8 * inch, 5.2 * inch])
        meta_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3EBDD")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1A252C")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBBBA0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend([meta_tbl, Spacer(1, 12)])

        # Visual Evidence (Original + Annotated or Video Snapshots)
        orig_img = self._safe_reportlab_image(entry.get("original_media_path"))
        ann_img = self._safe_reportlab_image(entry.get("annotated_media_path"))
        if orig_img or ann_img:
            story.append(Paragraph("Visual Evidence", section_style))
            img_cells = []
            img_captions = []
            if orig_img:
                img_cells.append(orig_img)
                img_captions.append("Original Underwater Photograph")
            if ann_img:
                img_cells.append(ann_img)
                img_captions.append("AI Annotated Detections")
            img_tbl = Table([img_cells, img_captions], colWidths=[3.45 * inch] * len(img_cells))
            img_tbl.setStyle(
                TableStyle(
                    [
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTSIZE", (0, 1), (-1, 1), 8.5),
                        ("TEXTCOLOR", (0, 1), (-1, 1), colors.HexColor("#463B2F")),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.extend([img_tbl, Spacer(1, 10)])
        elif entry.get("snapshots"):
            snap_imgs = []
            for snap in entry["snapshots"][:4]:
                im = self._safe_reportlab_image(snap, max_width=2.1 * inch, max_height=1.5 * inch)
                if im:
                    snap_imgs.append(im)
            if snap_imgs:
                story.append(Paragraph("Extracted Video Snapshots", section_style))
                rows = [snap_imgs[:2]]
                if len(snap_imgs) > 2:
                    rows.append(snap_imgs[2:4])
                snap_tbl = Table(rows)
                snap_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
                story.extend([snap_tbl, Spacer(1, 10)])

        # Organisms Table
        organisms = entry.get("organisms") or []
        story.append(Paragraph("Identified Organisms & Taxonomic Summary", section_style))
        if organisms:
            org_rows = [["Common / Label", "Scientific Name", "Rank", "Count / Tracks", "Max Conf."]]
            for org in organisms:
                display = org.get("common_name") or org.get("raw_label") or "Unknown"
                sci = org.get("scientific_name") or "—"
                rank = (org.get("taxonomic_rank") or "—").replace("_", " ")
                cnt = (
                    f"{org.get('estimated_track_count')} track(s) ({org.get('per_frame_detections')} frame hits)"
                    if org.get("estimated_track_count") is not None
                    else str(org.get("count", 1))
                )
                conf = f"{float(org.get('max_confidence', org.get('confidence', 0))) * 100:.1f}%"
                org_rows.append([display, sci, rank, cnt, conf])

            org_tbl = Table(
                org_rows,
                colWidths=[1.6 * inch, 1.75 * inch, 0.9 * inch, 1.85 * inch, 0.9 * inch],
            )
            org_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#061826")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#EAF4F5")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                        ("PADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.append(org_tbl)
        else:
            story.append(Paragraph("No organisms recorded in this entry.", body_style))

        # Video Timeline if present
        timestamps = entry.get("video_timestamps") or []
        if timestamps:
            story.append(Paragraph("Video Expedition Timeline", section_style))
            t_rows = [["Time", "Label", "Track", "Conf.", "Observation Note"]]
            for obs in timestamps[:25]:
                t_rows.append(
                    [
                        obs.get("timestamp_formatted", "00:00"),
                        obs.get("common_name") or obs.get("raw_label", ""),
                        f"#{obs['track_id']}" if obs.get("track_id") is not None else "—",
                        f"{float(obs.get('confidence', 0)) * 100:.0f}%",
                        (obs.get("description") or "")[:95],
                    ]
                )
            t_tbl = Table(
                t_rows,
                colWidths=[0.65 * inch, 1.5 * inch, 0.65 * inch, 0.65 * inch, 3.55 * inch],
            )
            t_tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0A3145")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                        ("PADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            story.append(t_tbl)

        # AI Summary & Field Notes
        if entry.get("ai_summary"):
            story.append(Paragraph("Observation Summary", section_style))
            story.append(Paragraph(str(entry["ai_summary"]), body_style))

        story.append(Paragraph("Naturalist Field Notes", section_style))
        story.append(
            Paragraph(entry.get("personal_notes") or "No additional field notes recorded.", body_style)
        )

        # References & Scientific Caveats
        refs = entry.get("scientific_references") or []
        if refs:
            story.append(Paragraph("Scientific References", section_style))
            for r in refs:
                name = r.get("name", "Reference")
                url = r.get("url", "")
                story.append(Paragraph(f"• {name}: {url}", body_style))

        story.append(Spacer(1, 14))
        story.append(
            Paragraph(
                "Scientific Disclaimer: Automated detections reflect local YOLO model inference "
                "under specific underwater visibility conditions. Higher taxonomic labels are not "
                "species claims, video track counts are estimates rather than population counts, "
                "and global OBIS distributions never establish an image's capture coordinates.",
                ParagraphStyle(
                    "FooterNote",
                    parent=body_style,
                    fontSize=8,
                    textColor=colors.HexColor("#5A4E3F"),
                ),
            )
        )

        doc.build(story)
        return buf.getvalue()

    def generate_csv_bytes(self, entry: Dict[str, Any]) -> bytes:
        """Export Field Journal observations and timestamps as UTF-8 CSV with Excel BOM."""
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "entry_id",
                "entry_title",
                "entry_type",
                "record_kind",
                "timestamp_sec",
                "timestamp_formatted",
                "track_id",
                "raw_label",
                "common_name",
                "scientific_name",
                "taxonomic_rank",
                "category",
                "count_or_tracks",
                "per_frame_detections",
                "confidence",
                "uncertain",
                "model_used",
                "observation_location",
                "observation_depth_m",
                "water_temp_c",
                "created_at",
            ]
        )

        organisms = entry.get("organisms") or []
        for org in organisms:
            writer.writerow(
                [
                    entry["id"],
                    entry["title"],
                    entry["entry_type"],
                    "organism_summary",
                    "",
                    "",
                    "",
                    org.get("raw_label", ""),
                    org.get("common_name", ""),
                    org.get("scientific_name", ""),
                    org.get("taxonomic_rank", ""),
                    org.get("category", ""),
                    org.get("estimated_track_count", org.get("count", "")),
                    org.get("per_frame_detections", org.get("count", "")),
                    org.get("max_confidence", org.get("confidence", "")),
                    org.get("uncertain_detections", org.get("uncertain", "")),
                    entry.get("model_used", ""),
                    entry.get("observation_location", ""),
                    entry.get("observation_depth_m", ""),
                    entry.get("water_temp_c", ""),
                    entry["created_at"],
                ]
            )

        for obs in entry.get("video_timestamps") or []:
            writer.writerow(
                [
                    entry["id"],
                    entry["title"],
                    entry["entry_type"],
                    "video_timeline_event",
                    obs.get("timestamp_sec", ""),
                    obs.get("timestamp_formatted", ""),
                    obs.get("track_id", ""),
                    obs.get("raw_label", ""),
                    obs.get("common_name", ""),
                    obs.get("scientific_name", ""),
                    obs.get("taxonomic_rank", ""),
                    obs.get("category", ""),
                    "",
                    "",
                    obs.get("confidence", ""),
                    obs.get("uncertain", ""),
                    entry.get("model_used", ""),
                    entry.get("observation_location", ""),
                    entry.get("observation_depth_m", ""),
                    entry.get("water_temp_c", ""),
                    entry["created_at"],
                ]
            )

        if not organisms and not (entry.get("video_timestamps") or []):
            writer.writerow(
                [
                    entry["id"],
                    entry["title"],
                    entry["entry_type"],
                    "field_note",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "",
                    entry.get("model_used", ""),
                    entry.get("observation_location", ""),
                    entry.get("observation_depth_m", ""),
                    entry.get("water_temp_c", ""),
                    entry["created_at"],
                ]
            )

        return ("\ufeff" + buf.getvalue()).encode("utf-8")
