import { useEffect } from "react";
import L from "leaflet";
import "leaflet.markercluster";
import { useMap } from "react-leaflet";

/**
 * Renders clustered OBIS occurrence markers cleanly inside react-leaflet using
 * leaflet.markercluster with high-contrast bioluminescent styling.
 */
export default function MarkerClusterLayer({ records, boundsTrigger }) {
  const map = useMap();

  useEffect(() => {
    if (!map) return;

    const clusterGroup = L.markerClusterGroup({
      showCoverageOnHover: false,
      maxClusterRadius: 48,
      iconCreateFunction: (cluster) => {
        const count = cluster.getChildCount();
        const size = count >= 100 ? 44 : count >= 15 ? 36 : 30;
        return L.divIcon({
          html: `<div><span>${count}</span></div>`,
          className: "ocean-cluster-icon",
          iconSize: L.point(size, size),
        });
      },
    });

    records.forEach((rec) => {
      const marker = L.circleMarker([rec.latitude, rec.longitude], {
        radius: 6,
        color: "#EAF4F5",
        weight: 1.5,
        fillColor: "#64D8E8",
        fillOpacity: 0.9,
      });

      const depthText =
        rec.depth_m !== null && rec.depth_m !== undefined
          ? `${rec.depth_m} m`
          : rec.minimum_depth_m !== null && rec.minimum_depth_m !== undefined
          ? `${rec.minimum_depth_m}–${rec.maximum_depth_m ?? rec.minimum_depth_m} m`
          : "Depth not recorded";

      const popupHtml = `
        <div style="min-width:220px;font-size:12px;line-height:1.45;">
          <div style="font-style:italic;font-weight:600;color:#64D8E8;font-size:14px;">
            ${escapeHtml(rec.scientific_name)}
          </div>
          <div style="margin-top:6px;">
            <strong>Coords:</strong> ${rec.latitude.toFixed(4)}, ${rec.longitude.toFixed(4)}<br/>
            <strong>Date:</strong> ${escapeHtml(String(rec.event_date || "Not recorded"))}<br/>
            <strong>Depth:</strong> ${escapeHtml(depthText)}<br/>
            <strong>Dataset:</strong> ${escapeHtml(rec.dataset_name || rec.institution_code || "OBIS contributor")}<br/>
            ${rec.water_body ? `<strong>Water body:</strong> ${escapeHtml(rec.water_body)}<br/>` : ""}
          </div>
          ${
            rec.source_url
              ? `<a href="${escapeHtml(rec.source_url)}" target="_blank" rel="noreferrer" style="display:inline-block;margin-top:8px;color:#64D8E8;text-decoration:underline;">View OBIS record ↗</a>`
              : ""
          }
        </div>
      `;
      marker.bindPopup(popupHtml);
      clusterGroup.addLayer(marker);
    });

    map.addLayer(clusterGroup);

    return () => {
      map.removeLayer(clusterGroup);
    };
  }, [map, records]);

  useEffect(() => {
    if (!map || !boundsTrigger || records.length === 0) return;
    const latLngs = records.map((r) => [r.latitude, r.longitude]);
    const bounds = L.latLngBounds(latLngs);
    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [36, 36], maxZoom: 7 });
    }
  }, [map, boundsTrigger, records]);

  return null;
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
