"""Re-run a recorded interview through the engine and compare the logs.

The event log stores every action the participant and researcher took, with
its time. Feeding the same actions back in, on a clock set to the recorded
times, should reproduce the log exactly. If it does not, the engine or the
policy now decides differently than it did when the interview was run, and
the first difference shows where.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import as_utc
from app.interview.engine import InterviewEngine, InvalidAction
from app.interview.policy import FollowUpPolicy
from app.models import Interview, InterviewEvent, Moment


class NotReplayable(Exception):
    pass


@dataclass
class ReplayResult:
    matches: bool
    recorded_events: int
    replayed_events: int
    first_difference: dict[str, Any] | None = None


class ReplayClock:
    def __init__(self, start: datetime) -> None:
        self.current = start

    def now(self) -> datetime:
        return self.current


def replay(db: Session, interview: Interview, policy: FollowUpPolicy) -> ReplayResult:
    recorded = list(interview.events)
    if not recorded or recorded[0].type != "started":
        raise NotReplayable("The interview has no start event")
    started = recorded[0].detail

    clock = ReplayClock(as_utc(recorded[0].created_at))
    copy = Interview(
        material_id=interview.material_id,
        mode=started["mode"],
        state="awaiting_answer",
        budget_seconds=started["budget_seconds"],
        max_followups=started.get("max_followups", interview.max_followups),
        moment_index=0,
        followups_used=0,
        moment_allowance_seconds=0,
        turns=[],
        events=[],
    )
    engine = InterviewEngine(None, copy, policy, clock, moments=_recorded_moments(db, recorded))
    engine.start()

    for event in recorded:
        if event.type != "action":
            continue
        clock.current = as_utc(event.created_at)
        try:
            _apply(engine, event.detail)
        except InvalidAction:
            break

    return _compare(recorded, copy.events)


def _recorded_moments(db: Session, recorded: list[InterviewEvent]) -> list[Moment]:
    """The moments in the order the interview met them, then any it never reached."""
    ids: list[str] = []
    for event in recorded:
        if event.type == "moment_opened":
            ids.append(event.detail["moment_id"])
        elif event.type == "finished":
            ids.extend(event.detail.get("moments_skipped", []))
    ids = list(dict.fromkeys(ids))

    declared = recorded[0].detail.get("moments", len(ids))
    if len(ids) < declared:
        raise NotReplayable("Replay needs a finished interview")

    by_id = {m.id: m for m in db.scalars(select(Moment).where(Moment.id.in_(ids)))}
    if len(by_id) != len(ids):
        raise NotReplayable("A moment from this interview no longer exists")
    return [by_id[moment_id] for moment_id in ids]


def _apply(engine: InterviewEngine, action: dict[str, Any]) -> None:
    name = action["name"]
    if name == "answer":
        engine.answer(action["text"])
    elif name == "approve":
        engine.approve(action.get("text"))
    elif name == "skip":
        engine.skip()
    elif name == "expire":
        engine.expire()
    elif name == "say":
        engine.say(action["text"])
    elif name == "next":
        engine.next_moment()
    elif name == "mode":
        engine.set_mode(action["mode"])
    elif name == "end":
        engine.end()
    else:
        raise NotReplayable(f"Unknown action in the log: {name}")


def _compare(recorded: list[InterviewEvent], replayed: list[InterviewEvent]) -> ReplayResult:
    result = ReplayResult(True, len(recorded), len(replayed))
    for position in range(max(len(recorded), len(replayed))):
        left = _view(recorded, position)
        right = _view(replayed, position)
        if left != right:
            result.matches = False
            result.first_difference = {"position": position, "recorded": left, "replayed": right}
            break
    return result


def _view(events: list[InterviewEvent], position: int) -> dict[str, Any] | None:
    if position >= len(events):
        return None
    return {"type": events[position].type, "detail": events[position].detail}
