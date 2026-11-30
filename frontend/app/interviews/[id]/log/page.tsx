"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  getInterviewEvents,
  type InterviewEvent,
  replayInterview,
  type ReplayResult,
} from "@/lib/api";
import { describe } from "@/lib/events";
import { formatClock } from "@/lib/format";

const WHO_LABEL = { ai: "AI", researcher: "Researcher", participant: "Participant", system: "System" };
const WHO_STYLE = {
  ai: "bg-blue-100 text-blue-900",
  researcher: "bg-amber-100 text-amber-900",
  participant: "bg-stone-200 text-stone-800",
  system: "bg-stone-100 text-stone-600",
};

export default function DecisionLogPage() {
  const { id } = useParams<{ id: string }>();
  const [events, setEvents] = useState<InterviewEvent[]>([]);
  const [decisionsOnly, setDecisionsOnly] = useState(false);
  const [replay, setReplay] = useState<ReplayResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getInterviewEvents(id)
      .then(setEvents)
      .catch(() => setError("Could not load the log."));
  }, [id]);

  async function handleReplay() {
    setError(null);
    try {
      setReplay(await replayInterview(id));
    } catch {
      setError("Only a finished interview can be replayed.");
    }
  }

  const startedAt = events.length > 0 ? Date.parse(events[0].created_at) : 0;
  const rows = events
    .filter((event) => !decisionsOnly || event.type === "followup_decided")
    .map((event) => ({ event, described: describe(event) }))
    .filter((row) => row.described !== null);

  return (
    <main className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-6 py-12">
      <div>
        <Link href={`/interviews/${id}`} className="text-sm text-blue-700 hover:underline">
          Back to interview
        </Link>
        <h1 className="mt-2 text-2xl font-semibold">Decision log</h1>
        <p className="mt-1 text-sm text-stone-600">
          Everything that happened in this interview, in order, with the reason for each decision.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-4">
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={decisionsOnly}
            onChange={(event) => setDecisionsOnly(event.target.checked)}
          />
          Follow-up decisions only
        </label>
        <button
          type="button"
          onClick={handleReplay}
          className="rounded-md border px-3 py-2 text-sm font-semibold hover:bg-stone-100"
        >
          Replay and compare
        </button>
      </div>

      {error && (
        <p role="alert" className="text-sm text-red-700">
          {error}
        </p>
      )}

      {replay && (
        <section
          className={`rounded-lg border p-4 text-sm ${
            replay.matches ? "border-green-700 bg-green-50" : "border-amber-600 bg-amber-50"
          }`}
        >
          {replay.matches ? (
            <p>
              Replay matched. Re-running the {replay.recorded_events} recorded events through the
              current engine gives the same log.
            </p>
          ) : (
            <>
              <p className="font-semibold">
                Replay differs from the recording at step {replay.first_difference?.position}.
              </p>
              <dl className="mt-2 flex flex-col gap-2">
                <div>
                  <dt className="font-medium">Recorded</dt>
                  <dd className="break-words font-mono text-xs">
                    {JSON.stringify(replay.first_difference?.recorded)}
                  </dd>
                </div>
                <div>
                  <dt className="font-medium">Now</dt>
                  <dd className="break-words font-mono text-xs">
                    {JSON.stringify(replay.first_difference?.replayed)}
                  </dd>
                </div>
              </dl>
            </>
          )}
        </section>
      )}

      <ol className="flex flex-col gap-2">
        {rows.map(({ event, described }) => (
          <li key={event.position} className="flex gap-3 rounded-lg border bg-white p-3 text-sm">
            <span className="w-12 shrink-0 font-mono text-stone-500">
              {formatClock((Date.parse(event.created_at) - startedAt) / 1000)}
            </span>
            <span
              className={`h-fit w-24 shrink-0 rounded px-2 py-0.5 text-center text-xs font-semibold ${WHO_STYLE[described!.who]}`}
            >
              {WHO_LABEL[described!.who]}
            </span>
            <span>{described!.text}</span>
          </li>
        ))}
      </ol>
    </main>
  );
}
