import type { InterviewEvent } from "@/lib/api";

const REASONS: Record<string, string> = {
  followup_limit_reached: "the follow-up limit was reached",
  moment_time_used: "this moment had used its share of the time",
  nothing_to_follow_up: "nothing in the answer called for a follow-up",
  would_repeat_question: "the follow-up would have repeated an earlier question",
  time_up: "the time budget was used up",
  skipped_by_researcher: "the researcher skipped it",
  advanced_by_researcher: "the researcher moved on",
  ended_by_researcher: "the researcher ended the interview",
  completed: "every moment was covered",
};

const reason = (value: unknown) => REASONS[String(value)] ?? String(value);
const quote = (value: unknown) => `“${String(value)}”`;

export type Described = { who: "ai" | "researcher" | "participant" | "system"; text: string };

/** Turns one logged event into a sentence a researcher can read. */
export function describe(event: InterviewEvent): Described | null {
  const d = event.detail;
  switch (event.type) {
    case "started":
      return {
        who: "system",
        text: `Interview started: ${d.moments} moments, ${Number(d.budget_seconds) / 60} minutes, mode ${String(d.mode).replaceAll("_", " ")}.`,
      };
    case "moment_opened":
      return {
        who: "system",
        text: `Opened a moment and allowed it ${d.allowance_seconds} s.`,
      };
    case "question_proposed":
      return { who: "ai", text: `Proposed ${quote(d.question)} and waited for approval.` };
    case "question_suggested":
      return { who: "ai", text: `Suggested ${quote(d.question)} to the researcher.` };
    case "question_approved":
      return {
        who: "researcher",
        text: d.edited ? `Approved an edited question: ${quote(d.after)}.` : "Approved the question.",
      };
    case "question_skipped":
      return { who: "researcher", text: `Skipped ${quote(d.question)}.` };
    case "question_replaced":
      return { who: "researcher", text: `Set aside ${quote(d.question)} to ask their own.` };
    case "approval_timed_out":
      return { who: "system", text: `No approval in time, so the AI stayed silent.` };
    case "question_asked":
      return {
        who: d.speaker === "ai" ? "ai" : "researcher",
        text: `Asked ${quote(d.question)}.`,
      };
    case "answer_received":
      return { who: "participant", text: `Answered (${d.words} words).` };
    case "followup_decided": {
      const blocked = d.blocked_question
        ? ` A leading question was blocked: ${quote(d.blocked_question)}.`
        : "";
      const numbers = ` Follow-ups ${d.followups_used}/${d.max_followups}, ${d.moment_seconds} s of ${d.moment_allowance_seconds} s on this moment, ${d.remaining_seconds} s left.`;
      return {
        who: "ai",
        text:
          d.decision === "follow_up"
            ? `Decided to follow up (${reason(d.reason)}).${blocked}${numbers}`
            : `Decided to move on because ${reason(d.reason)}.${blocked}${numbers}`,
      };
    }
    case "moment_closed":
      return {
        who: "system",
        text: `Closed the moment after ${d.seconds} s because ${reason(d.reason)}.`,
      };
    case "mode_changed":
      return {
        who: "researcher",
        text: `Changed mode from ${String(d.before).replaceAll("_", " ")} to ${String(d.after).replaceAll("_", " ")}.`,
      };
    case "finished": {
      const skipped = Array.isArray(d.moments_skipped) ? d.moments_skipped.length : 0;
      return {
        who: "system",
        text: `Finished after ${d.seconds} s because ${reason(d.reason)}. Covered ${d.moments_covered} moments, skipped ${skipped}.`,
      };
    }
    default:
      // "action" events duplicate what the lines above already say.
      return null;
  }
}
