import json
import os
from pathlib import Path
from typing import Literal, Protocol

import httpx
from pydantic import StrictInt

from .schemas import Input

PROMPT_VERSION = "recap-v1"
PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.txt").read_text()


class Claim(Input):
    deliverable_id: StrictInt
    statement: str
    proof_url: str


class DraftOutput(Input):
    tone: Literal["appreciative", "concise"]
    claims: list[Claim]


class RecapProvider(Protocol):
    source: str

    def generate(self, evidence: list[dict]) -> DraftOutput: ...


class SimulatedProvider:
    source = "simulated"

    def generate(self, evidence):
        return DraftOutput(tone="appreciative", claims=evidence)


class ChatCompletionsProvider:
    source = "model"

    def __init__(self, endpoint, model, api_key=None):
        self.endpoint = endpoint
        self.model = model
        self.api_key = api_key

    def generate(self, evidence):
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        response = httpx.post(
            self.endpoint,
            headers=headers,
            timeout=8.0,
            json={
                "model": self.model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": json.dumps(evidence)},
                ],
            },
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return DraftOutput.model_validate_json(content)


def get_provider():
    mode = os.getenv("HUB_RECAP_PROVIDER", "off")
    if mode == "simulated":
        return SimulatedProvider()
    if mode == "chat":
        endpoint, model = os.getenv("HUB_RECAP_ENDPOINT"), os.getenv("HUB_RECAP_MODEL")
        if endpoint and model:
            return ChatCompletionsProvider(endpoint, model, os.getenv("HUB_RECAP_API_KEY"))
    return None


def verify_claims(draft, evidence):
    expected = {item["deliverable_id"]: item for item in evidence}
    seen = set()
    for claim in draft.claims:
        if claim.deliverable_id in seen or expected.get(claim.deliverable_id) != claim.model_dump():
            raise ValueError("A claim does not match the source record.")
        seen.add(claim.deliverable_id)
    if seen != expected.keys():
        raise ValueError("The draft omitted a supplied source record.")
