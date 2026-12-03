from backend.chat_quality import repetition_start, system_instruction


def test_reported_loop():
    assert repetition_start("Aap er "+"kono kono jago jay, "*8)==7
    assert repetition_start("চেষ্টা করুন। চেষ্টা করুন। চেষ্টা করুন।")==0
    assert repetition_start("How are you? I’m well. How are you feeling today?") is None


def test_language_names():
    assert "Answer in English" in system_instruction("en","How are you?")
    assert "Bangladeshi Bengali" in system_instruction("bn-BD","হ্যালো")
