import asyncio
import pytest
from backend.answer_verification import verified_chunks


def render(parts):
    async def pieces():
        for part in parts:
            yield part
    async def collect():
        return "".join([text async for text in verified_chunks(pieces(), "en", "Explain")])
    return asyncio.run(collect())


@pytest.mark.parametrize("parts",[
    ["Your moon is in ", "Virgo."], ["Read ht", "tps://invented.invalid."],
    ["The ceremony starts at 07", ":15."], ["আপনার লগ্ন ", "মেষ।"],
    ["Your current Mahadasha ", "is Mars."],["You will definitely ", "marry him."],
])
def test_unsupported_sentence_is_withheld_across_token_boundaries(parts):
    assert render(parts).startswith("I don’t have a verified")


def test_normal_chat_preserves_stream_contents():
    assert render(["Hello. ", "How are ", "you?"]) == "Hello. How are you?"

@pytest.mark.parametrize("parts", [
    ["এই পুজো হবে ", "২০৩২ সালে।"],
    ["See ｈｔ", "ｔｐｓ：／／example.invalid"],
])
def test_equivalent_scripts_do_not_bypass_grounding_checks(parts):
    assert render(parts).startswith("I don’t have a verified")


def test_display_preserves_user_script_in_ordinary_text():
    assert render(["আমার কাছে ২টি বই আছে।"]) == "আমার কাছে ২টি বই আছে।"
