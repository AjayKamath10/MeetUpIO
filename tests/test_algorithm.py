from datetime import datetime
from types import SimpleNamespace

from app.services.algorithm_service import find_top_windows


def slot(pid, sh, eh, day=1):
    return SimpleNamespace(
        participant_id=pid,
        start_time=datetime(2026, 1, day, sh),
        end_time=datetime(2026, 1, day, eh),
    )


def test_empty():
    assert find_top_windows([], total_participants=3) == []


def test_everyone_overlaps_is_full_match():
    res = find_top_windows([slot(1, 10, 14), slot(2, 12, 16), slot(3, 11, 13)], 3)
    assert res[0]["count"] == 3
    assert res[0]["is_full_match"] is True
    assert (res[0]["start"].hour, res[0]["end"].hour) == (12, 13)


def test_partial_overlap():
    res = find_top_windows([slot(1, 10, 12), slot(2, 11, 13), slot(3, 20, 21)], 3)
    assert res[0]["count"] == 2
    assert res[0]["is_full_match"] is False
    assert (res[0]["start"].hour, res[0]["end"].hour) == (11, 12)


def test_person_with_two_slots_counted_once():
    res = find_top_windows([slot(1, 10, 12), slot(1, 11, 13), slot(1, 13, 14), slot(2, 10, 14)], 2)
    assert len(res) == 1
    assert res[0]["count"] == 2
    assert (res[0]["start"].hour, res[0]["end"].hour) == (10, 14)
    assert res[0]["is_full_match"] is True


def test_below_quorum_dropped():
    # 4 people, quorum 2; only single-person coverage elsewhere
    res = find_top_windows([slot(1, 10, 12), slot(2, 11, 12), slot(3, 15, 16), slot(4, 18, 19)], 4)
    assert len(res) == 1
    assert res[0]["count"] == 2
    assert find_top_windows([slot(1, 10, 11), slot(2, 12, 13), slot(3, 14, 15)], 3) == []


def test_top3_non_overlapping_ordering():
    avail = [
        slot(1, 10, 12, day=1), slot(2, 10, 12, day=1), slot(3, 10, 12, day=1),  # 3 people, 2h
        slot(1, 9, 12, day=2), slot(2, 9, 12, day=2),                            # 2 people, 3h
        slot(1, 9, 10, day=3), slot(2, 9, 10, day=3),                            # 2 people, 1h
        slot(1, 9, 10, day=4), slot(2, 9, 10, day=4),                            # 2 people, 1h
    ]
    res = find_top_windows(avail, 3, k=3)
    assert [w["count"] for w in res] == [3, 2, 2]
    assert res[1]["start"].day == 2
    assert res[2]["start"].day == 3  # tie broken by earlier start
    for i, a in enumerate(res):
        for b in res[i + 1:]:
            assert a["end"] <= b["start"] or b["end"] <= a["start"]
