from app.clock import get_clock
from app.interview.policy import FollowUpProposal, get_followup_policy
from app.main import app
from tests.helpers import LONG, WORRIED, FakeClock, act, start


def run_varied_interview(client, material_id, clock):
    """Touches every kind of action so the replay has something to get wrong."""
    interview = start(client, material_id, mode="ai_asks_first", budget_minutes=10)
    clock.advance(5)
    interview = act(client, interview, "approve", text="Why start with thirds and fifths?")
    clock.advance(40)
    interview = act(client, interview, "answer", text=WORRIED)
    clock.advance(20)
    interview = act(client, interview, "expire")
    interview = act(client, interview, "say", text="What happened next?")
    clock.advance(30)
    interview = act(client, interview, "answer", text=LONG)
    interview = act(client, interview, "mode", mode="ai_leads")
    clock.advance(15)
    interview = act(client, interview, "next")
    clock.advance(45)
    interview = act(client, interview, "answer", text="Not sure.")
    clock.advance(10)
    return act(client, interview, "end")


def test_replay_reproduces_the_recorded_log(client, material_id, clock):
    interview = run_varied_interview(client, material_id, clock)
    assert interview["state"] == "finished"

    # The clock has moved on; replay must use the recorded times, not this one.
    clock.advance(3600)
    result = client.post(f"/interviews/{interview['id']}/replay").json()

    assert result["matches"] is True
    assert result["first_difference"] is None
    assert result["recorded_events"] == result["replayed_events"] > 20


def test_replay_shows_where_a_new_policy_decides_differently(client, material_id, clock):
    interview = start(client, material_id, mode="ai_leads", max_followups=1)
    for _ in range(3):
        clock.advance(30)
        interview = act(client, interview, "answer", text=LONG)
    assert interview["state"] == "finished"

    class Curious:
        def propose(self, answer, moment_question):
            return FollowUpProposal("What else was on your mind?", "always asks")

    app.dependency_overrides[get_followup_policy] = lambda: Curious()
    result = client.post(f"/interviews/{interview['id']}/replay").json()

    assert result["matches"] is False
    difference = result["first_difference"]
    assert difference["recorded"]["type"] == "followup_decided"
    assert difference["recorded"]["detail"]["decision"] == "move_on"
    assert difference["replayed"]["detail"]["decision"] == "follow_up"


def test_replay_does_not_change_the_interview(client, material_id, clock):
    interview = run_varied_interview(client, material_id, clock)
    before = client.get(f"/interviews/{interview['id']}/events").json()

    client.post(f"/interviews/{interview['id']}/replay")

    assert client.get(f"/interviews/{interview['id']}/events").json() == before
    assert client.get(f"/interviews/{interview['id']}").json()["turns"] == interview["turns"]


def test_unfinished_interview_cannot_be_replayed(client, material_id, clock):
    interview = start(client, material_id, mode="ai_leads")
    assert client.post(f"/interviews/{interview['id']}/replay").status_code == 409
    assert client.post("/interviews/nope/replay").status_code == 404


def test_replay_matches_when_the_clock_moves_within_an_action(client, material_id):
    """A real clock advances between two reads inside one request."""

    class DriftingClock(FakeClock):
        def now(self):
            self.advance(0.4)
            return self.current

    app.dependency_overrides[get_clock] = lambda: drifting
    drifting = DriftingClock()

    interview = start(client, material_id, mode="ai_leads", budget_minutes=5)
    for answer in (WORRIED, LONG, LONG, "Not sure.", LONG):
        interview = act(client, interview, "answer", text=answer)
        if interview["state"] == "finished":
            break
    assert interview["state"] == "finished"

    result = client.post(f"/interviews/{interview['id']}/replay").json()
    assert result["matches"] is True, result["first_difference"]
