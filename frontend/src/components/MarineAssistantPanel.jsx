import React, { useEffect, useState } from "react";
import {
  Bot,
  ExternalLink,
  Loader2,
  Lock,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { getHealth, sendChatMessage } from "../services/api";

const PHOTO_PROMPTS = [
  "What animals appeared in this photo?",
  "How many different marine animal types were detected?",
  "Which species had the highest confidence?",
  "What is the habitat and conservation status of these species?",
];

const VIDEO_PROMPTS = [
  "What animals appeared in this video?",
  "Summarise this expedition",
  "Which species had the highest confidence?",
  "When did the first organism appear?",
  "What is the habitat and environmental threats?",
  "Is this animal endangered?",
];

export default function MarineAssistantPanel({
  analysisId,
  journalEntryId = null,
  contextKind = "photo", // "photo" | "video"
}) {
  const [geminiAvailable, setGeminiAvailable] = useState(false);
  const [geminiModel, setGeminiModel] = useState("");
  const [allowMediaUpload, setAllowMediaUpload] = useState(false);
  const [preferLocalMode, setPreferLocalMode] = useState(false);

  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    getHealth()
      .then((h) => {
        setGeminiAvailable(Boolean(h?.capabilities?.gemini_configured));
        setGeminiModel(h?.capabilities?.gemini_model || "");
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    setMessages([]);
    setError(null);
  }, [analysisId, journalEntryId]);

  const suggestions = contextKind === "video" ? VIDEO_PROMPTS : PHOTO_PROMPTS;

  async function askQuestion(text) {
    const q = text.trim();
    if (!q || loading) return;

    const history = messages.map((m) => ({ role: m.role, content: m.content }));
    setMessages((prev) => [...prev, { role: "user", content: q }]);
    setQuestion("");
    setLoading(true);
    setError(null);

    try {
      const res = await sendChatMessage({
        question: q,
        analysis_id: analysisId || null,
        journal_entry_id: journalEntryId || null,
        allow_external_media_upload: allowMediaUpload,
        prefer_local_mode: preferLocalMode,
        history,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.answer,
          mode: res.mode,
          modeLabel: res.mode_label,
          citations: res.citations || [],
          disclaimer: res.disclaimer,
          externalMediaShared: res.external_media_shared,
        },
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="rounded-2xl border border-[#0A3145] bg-[#061826]/75 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#0A3145] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-[#64D8E8]" />
            <h2 className="font-serif text-2xl font-semibold text-[#EAF4F5]">
              Marine Exploration Assistant
            </h2>
          </div>
          <p className="mt-1 text-xs text-[#EAF4F5]/70">
            Ask general questions with Gemini; claims about your observations stay
            grounded in detections, timestamps, and scientific records.
          </p>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[11px] ${
            geminiAvailable && !preferLocalMode
              ? "border-[#64D8E8]/40 bg-[#0A3145] text-[#64D8E8]"
              : "border-amber-400/35 bg-amber-950/35 text-amber-200"
          }`}
        >
          {geminiAvailable && !preferLocalMode ? (
            <>
              <Sparkles className="h-3.5 w-3.5" />
              Gemini Ready ({geminiModel})
            </>
          ) : (
            <>
              <Lock className="h-3.5 w-3.5" />
              Local Query Mode (Non-Generative)
            </>
          )}
        </span>
      </div>

      {/* Privacy & Mode Controls */}
      <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#0A3145] bg-[#020B13]/65 px-3.5 py-2.5 text-xs text-[#EAF4F5]/80">
        {geminiAvailable ? (
          <>
            <label className="flex cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={allowMediaUpload}
                onChange={(e) => setAllowMediaUpload(e.target.checked)}
                className="accent-[#64D8E8]"
              />
              <ShieldCheck className="h-4 w-4 text-[#64D8E8]" />
              <span>
                Consent to share uploaded image / video snapshots with Google Gemini
              </span>
            </label>
            <label className="flex cursor-pointer items-center gap-2 text-[#EAF4F5]/70">
              <input
                type="checkbox"
                checked={preferLocalMode}
                onChange={(e) => setPreferLocalMode(e.target.checked)}
                className="accent-[#64D8E8]"
              />
              <span>Force local non-generative mode</span>
            </label>
          </>
        ) : (
          <p className="text-[11px] text-[#EAF4F5]/70">
            Running in local non-generative observation query mode (no{" "}
            <span className="font-mono">GEMINI_API_KEY</span> configured). No data
            leaves your machine.
          </p>
        )}
      </div>

      {/* Suggested Questions */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {suggestions.map((s) => (
          <button
            key={s}
            type="button"
            disabled={loading}
            onClick={() => askQuestion(s)}
            className="rounded-full border border-[#0A3145] bg-[#020B13]/80 px-3 py-1 text-[11px] text-[#EAF4F5]/80 transition hover:border-[#64D8E8] hover:text-[#64D8E8]"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Conversation Transcript */}
      {messages.length > 0 && (
        <div className="mt-4 max-h-80 space-y-3 overflow-y-auto pr-1">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`rounded-xl p-3.5 text-sm ${
                m.role === "user"
                  ? "ml-8 border border-[#087E8B]/40 bg-[#0A3145]/60 text-[#EAF4F5]"
                  : "mr-4 border border-[#0A3145] bg-[#020B13]/85 text-[#EAF4F5]/90"
              }`}
            >
              {m.role === "assistant" && (
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono uppercase tracking-wider text-[#64D8E8]">
                  <span>{m.modeLabel}</span>
                  {m.externalMediaShared && <span>Consented media attached</span>}
                </div>
              )}
              <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>

              {m.citations?.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-[#0A3145] pt-2">
                  {m.citations.map((cit, cIdx) =>
                    cit.url ? (
                      <a
                        key={cIdx}
                        href={cit.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-full border border-[#0A3145] bg-[#061826] px-2.5 py-0.5 text-[10px] text-[#64D8E8] hover:underline"
                      >
                        {cit.label}
                        <ExternalLink className="h-2.5 w-2.5" />
                      </a>
                    ) : (
                      <span
                        key={cIdx}
                        className="rounded-full border border-[#0A3145] bg-[#061826] px-2.5 py-0.5 text-[10px] text-[#EAF4F5]/75"
                      >
                        {cit.label}
                      </span>
                    )
                  )}
                </div>
              )}

              {m.disclaimer && (
                <p className="mt-2 text-[10px] text-[#EAF4F5]/50">{m.disclaimer}</p>
              )}
            </div>
          ))}
        </div>
      )}

      {error && (
        <p className="mt-3 text-xs text-rose-300">Assistant error: {error}</p>
      )}

      {/* Input Form */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          askQuestion(question);
        }}
        className="mt-4 flex gap-2"
      >
        <input
          type="text"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder={
            geminiAvailable
              ? "Ask about your marine observations or a general question..."
              : "Ask about detected species, timestamps, habitat, or conservation..."
          }
          className="flex-1 rounded-xl border border-[#0A3145] bg-[#020B13] px-3.5 py-2.5 text-sm text-[#EAF4F5] placeholder:text-[#EAF4F5]/40 focus:border-[#64D8E8] focus:outline-none"
        />
        <button
          type="submit"
          disabled={!question.trim() || loading}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#087E8B] px-4 py-2.5 text-xs font-semibold text-[#EAF4F5] hover:bg-[#0A98A8] disabled:opacity-45"
        >
          {loading ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Send className="h-4 w-4" />
          )}
          Ask
        </button>
      </form>
    </section>
  );
}
