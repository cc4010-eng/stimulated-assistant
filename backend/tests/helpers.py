from datetime import UTC, datetime, timedelta

from app.interview.policy import FollowUpProposal, get_followup_policy
from app.main import app

LONG = "It was a routine part of the lesson and I just moved to the next example as planned."
WORRIED = "I let it go for now since I was worried he would stop talking if I corrected him."


class FakeClock:
    def __init__(self):
        self.current = datetime(2026, 1, 1, 9, 0, tzinfo=UTC)

    def now(self):
        return self.current

    def advance(self, seconds):
        self.current += timedelta(seconds=seconds)


class ScriptedPolicy:
    """Proposes the given follow-ups in order, then nothing."""

    def __init__(self, *questions):
        self.questions = list(questions)

    def propose(self, answer, moment_question):
        if self.questions:
            return FollowUpProposal(self.questions.pop(0), "scripted")
        return FollowUpProposal(None, "script finished")


def use_policy(policy):
    app.dependency_overrides[get_followup_policy] = lambda: policy


def start(client, material_id, **options):
    response = client.post(f"/materials/{material_id}/interviews", json=options)
    assert response.status_code == 201, response.text
    return response.json()


def act(client, interview, action, **body):
    response = client.post(f"/interviews/{interview['id']}/{action}", json=body or None)
    assert response.status_code == 200, response.text
    return response.json()


def events(client, interview):
    return client.get(f"/interviews/{interview['id']}/events").json()


def spoken(interview):
    return [(turn["speaker"], turn["text"]) for turn in interview["turns"]]
