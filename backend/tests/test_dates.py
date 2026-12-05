from datetime import date

import pytest

from backend.dates import Unsettled, normalise, question


@pytest.mark.parametrize("text, expected", [
    ("৫ ডিসেম্বর ২০২৬", "2026-12-05"),
    ("৫ই ডিসেম্বর, ২০২৬", "2026-12-05"),
    ("২০২৬-১২-০৫", "2026-12-05"),
    ("২০২৬/১২/৫", "2026-12-05"),
    ("১৯৯৯ সালের ১৩ অক্টোবর", "1999-10-13"),
    ("১৩-১০-১৯৯৯", "1999-10-13"),
    ("১৩/১০/1999", "1999-10-13"),
    ("২১শে ফেব্রুয়ারি ১৯৫২", "1952-02-21"),
    ("5 December 2026", "2026-12-05"),
    ("December 5, 2026", "2026-12-05"),
    ("13th Oct 1999", "1999-10-13"),
    ("Sept 9 2001", "2001-09-09"),
    ("31/12/2099", "2099-12-31"),
    ("05/05/2026", "2026-05-05"),
])
def test_dates_in_either_script_become_iso(text, expected):
    normal, unsettled = normalise(text)
    assert expected in normal and not unsettled


@pytest.mark.parametrize("text, expected", [
    ("সকাল ৭টা ৩০ মিনিট", "07:30"),
    ("সকাল ৭টা ৩০ মিনিটে", "07:30"),
    ("বিকেল ৫টা", "17:00"),
    ("সন্ধ্যা ৬:৪৫", "18:45"),
    ("রাত ১১টা ১৫ মিনিট", "23:15"),
    ("রাত ১২টা", "00:00"),
    ("রাত ২টা", "02:00"),
    ("দুপুর ১১টা", "11:00"),
    ("দুপুর ১২টা", "12:00"),
    ("দুপুর ২টা", "14:00"),
    ("ভোর ৪টা", "04:00"),
    ("প্রভাতে ৫টা ১৫ মিনিটে", "05:15"),
    ("সকাল ১১টা", "11:00"),
    ("রাত ৮টা", "20:00"),
    ("বিকেল ১৭:৩০", "17:30"),
    ("সকাল সাড়ে ৭টা", "07:30"),
    ("বিকেল সোয়া ৩টা", "15:15"),
    ("সকাল পৌনে ৮টা", "07:45"),
    ("১৮:৪০", "18:40"),
    ("6:05 pm", "06:05 pm"),  # am and pm are left to the existing clock parser.
])
def test_times_become_24_hour(text, expected):
    normal, unsettled = normalise(text)
    assert expected in normal and not unsettled


def test_text_outside_dates_and_times_is_left_alone():
    normal, unsettled = normalise("রিয়া ৫ ডিসেম্বর ২০২৬ সকাল ৭টায় কলকাতায় এল। Room 12, flat ৩।")
    assert normal == "রিয়া 2026-12-05 07:00 কলকাতায় এল। Room 12, flat 3।"
    assert not unsettled


def test_numbers_that_are_not_dates_stay_numbers():
    for text in ("১২৩৪৫", "phone 9830012345", "১২/১২", "তিথি ৫", "2026", "version 1.2.3"):
        assert normalise(text) == (text.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")), [])


def test_a_day_month_order_that_could_go_either_way_is_asked_about():
    normal, unsettled = normalise("০৫/১২/২০২৬")
    assert normal == "05/12/2026"
    assert unsettled == [Unsettled("০৫/১২/২০২৬", "day or month", (date(2026, 12, 5), date(2026, 5, 12)))]
    assert question(unsettled, bn=True) == ("০৫/১২/২০২৬ বলতে কোন তারিখ বোঝাচ্ছেন: ৫ ডিসেম্বর ২০২৬, না ১২ মে ২০২৬? "
                                           "তারিখটি ২০২৬-১২-০৫ আকারে লিখতে পারেন।")
    assert question(unsettled, bn=False) == "Does 05/12/2026 mean 5 December 2026 or 12 May 2026? You can also write it as YYYY-MM-DD."


def test_an_hour_without_a_part_of_the_day_is_asked_about():
    normal, unsettled = normalise("জন্ম ৭টা ৩০ মিনিটে")
    assert "07:30" not in normal and "19:30" not in normal
    assert unsettled[0].reason == "morning or evening" and unsettled[0].choices == ("07:30", "19:30")


@pytest.mark.parametrize("text, reason", [
    ("৩১ ফেব্রুয়ারি ২০২৬", "no such date"),
    ("২০২৬-১৩-০৫", "no such date"),
    ("৩১/০৪/২০২৬", "no such date"),
    ("৩২/১৩/২০২৬", "no such date"),
    ("সকাল ১৩টা", "no such time"),
    ("দুপুর ৭টা", "no such time"),
    ("দুপুর ১০টা", "no such time"),
    ("বিকেল ১টা", "no such time"),
    ("সকাল ১২টা", "no such time"),
    ("সন্ধ্যা ২টা", "no such time"),
    ("রাত ৫টা", "no such time"),
    ("সকাল ১৮:০০", "no such time"),
    ("সকাল ৭টা ৭৫ মিনিট", "no such time"),
    ("২৫:১০", "no such time"),
    ("১৫ বৈশাখ ১৪৩৩", "bengali calendar"),
])
def test_impossible_dates_and_other_calendars_are_reported_not_guessed(text, reason):
    _, unsettled = normalise(text)
    assert [item.reason for item in unsettled] == [reason]
    assert question(unsettled, bn=True) and question(unsettled, bn=False)


def test_mixed_numerals_and_several_expressions():
    normal, unsettled = normalise("1999 সালের ১৩ Oct না, ১৪ অক্টোবর ১৯৯৯ রাত ১০টা")
    assert "1999-10-13" in normal and "1999-10-14" in normal and "22:00" in normal
    assert not unsettled


@pytest.mark.parametrize("text", ["সকাল ৭টা\u09df", "সকাল ৭টা\u09af\u09bc", "সকাল সা\u09dcে ৬টা", "সকাল সা\u09a1\u09bcে ৬টা"])
def test_both_unicode_spellings_of_nukta_letters_are_read(text):
    normal, unsettled = normalise(text)
    assert ("07:00" in normal or "06:30" in normal) and not unsettled and "\u09df" not in normal and "\u09bc" not in normal


# A night time after midnight and the date it belongs to

def test_the_night_after_a_date_moves_to_the_next_date():
    normal, unsettled = normalise("২ ডিসেম্বর ১৯৯৯ দিবাগত রাত ২টা ১০ মিনিট")
    assert normal == "1999-12-03 02:10" and not unsettled
    normal, unsettled = normalise("৩১ ডিসেম্বর ১৯৯৯ দিবাগত রাত ১২টা")
    assert normal == "2000-01-01 00:00" and not unsettled


def test_a_night_time_after_midnight_beside_a_date_is_asked_about():
    normal, unsettled = normalise("২ ডিসেম্বর ১৯৯৯ রাত ২টা ১০ মিনিট")
    assert normal.startswith("1999-12-02 ") and "02:10" not in normal
    assert unsettled == [Unsettled("রাত ২টা ১০ মিনিট", "which date", ("02:10", date(1999, 12, 2), date(1999, 12, 3)))]
    assert question(unsettled, bn=True) == ("রাত ২টা ১০ মিনিট বলতে কি ২ ডিসেম্বর ১৯৯৯ 02:10, না ২ ডিসেম্বর ১৯৯৯ দিবাগত রাত, "
                                           "অর্থাৎ ৩ ডিসেম্বর ১৯৯৯ 02:10? তারিখ ও সময় একসঙ্গে লিখুন, যেমন 1999-12-03 02:10।")


@pytest.mark.parametrize("text", ["২ ডিসেম্বর ১৯৯৯ রাত ১১টা", "২ ডিসেম্বর ১৯৯৯ ভোর ৪টা", "২ ডিসেম্বর ১৯৯৯ রাত ০৪:৩০", "রাত ২টা"])
def test_other_times_keep_their_date(text):
    # Before midnight, dawn, a 24-hour clock without রাত, or no date at all: nothing to link.
    normal, unsettled = normalise(text.replace("রাত ০৪:৩০", "০৪:৩০"))
    assert not unsettled


def test_a_date_given_elsewhere_makes_a_night_time_after_midnight_a_question():
    assert normalise("রাত ২টা")[1] == []
    assert [item.reason for item in normalise("রাত ২টা", dated=True)[1]] == ["which date"]
    assert [item.reason for item in normalise("দিবাগত রাত ২টা", dated=True)[1]] == ["which date"]
