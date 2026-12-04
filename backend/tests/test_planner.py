import asyncio
import pytest
from backend.planner import resolve_plan,explicit_plan


@pytest.mark.parametrize("message",[
    "Can we just talk for a moment?", "My grandmother passed away. Please listen.",
    "একটু গল্প করবে?", "Aj adda debo?", "Which tea did I mention earlier?"
])
def test_ordinary_turn_does_not_request_a_profile_or_model_classifier(message):
    for active in (False,True):
        plan=asyncio.run(resolve_plan(message,active,"unused"))
        assert plan.tasks==["ordinary"] and plan.action=="new"


def test_compound_plan_preserves_independent_tasks():
    plan=explicit_plan("Compare our charts, check compatibility and find a wedding date")
    assert plan.person=="multiple"
    assert set(plan.tasks)=={"chart","compatibility","muhurta"}
