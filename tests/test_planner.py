import asyncio
import json
import pytest

from app.services.llm.planner import PlannerService, IntentPlan


class FakeLLM:
    def __init__(self, response: str):
        self.response = response

    async def generate(self, messages, temperature: float = 0.0, max_tokens: int = 256):
        return self.response


@pytest.mark.asyncio
async def test_planner_parses_json_direct():
    llm = FakeLLM('{"intent":"weather_query","params":{"location_name":"Paris"},"notes":"ok"}')
    planner = PlannerService(llm)
    plan = await planner.parse_intent("weather in Paris", 1.0, 2.0)
    assert isinstance(plan, IntentPlan)
    assert plan.intent == "weather_query"
    assert plan.params["location_name"] == "Paris"
    assert plan.params["lat"] == 1.0 and plan.params["lng"] == 2.0


@pytest.mark.asyncio
async def test_planner_parses_code_fenced_json():
    fenced = """```json\n{\n  \"intent\": \"nearest_airport\",\n  \"params\": {},\n  \"notes\": \"ok\"\n}\n```"""
    planner = PlannerService(FakeLLM(fenced))
    plan = await planner.parse_intent("nearest airport", 10.0, 20.0)
    assert plan.intent == "nearest_airport"
    assert plan.params["lat"] == 10.0 and plan.params["lng"] == 20.0


@pytest.mark.asyncio
async def test_planner_handles_invalid_then_fallback():
    # Include stray text with valid JSON substring
    resp = "result: {\"intent\": \"chit_chat\", \"params\": {}, \"notes\": \"hi\"} end"
    planner = PlannerService(FakeLLM(resp))
    plan = await planner.parse_intent("hello", 0.0, 0.0)
    assert plan.intent == "chit_chat"
    assert plan.params["lat"] == 0.0 and plan.params["lng"] == 0.0
