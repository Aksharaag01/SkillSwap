"""The matching formulas, with hand-computed expectations."""

from itertools import product

import pytest

from apps.matching.scoring import (
    NEUTRAL,
    WEIGHTS,
    Facts,
    availability,
    coverage,
    learning_match,
    level_fit,
    overlap_minutes,
    preferences,
    shared_goals,
    wanted_goal,
)

NAMES = {"py": "Python", "react": "React", "sql": "SQL"}


def person(id="a", **kwargs):
    for key in ("goals", "interests"):
        kwargs[key] = frozenset(kwargs.get(key, ()))
    return Facts(id=id, **kwargs)


def test_weights_are_the_specified_formula():
    assert WEIGHTS == {"skill": 0.40, "goal": 0.25, "availability": 0.20, "preference": 0.15}
    assert sum(WEIGHTS.values()) == pytest.approx(1)


def test_level_fit_falls_as_the_teacher_falls_short():
    assert [level_fit(offered, 4) for offered in (4, 3, 2, 1)] == [1.0, 0.6, 0.3, 0.1]
    assert level_fit(4, 1) == 1.0


def test_coverage_mixes_best_skill_and_breadth():
    assert coverage({"py": 2}, {"py": 3}) == (1.0, ["py"])
    score, skills = coverage({"py": 2, "react": 2}, {"py": 3})
    assert score == pytest.approx(0.7 + 0.3 * 0.5) and skills == ["py"]
    assert coverage({"py": 2}, {"react": 4}) == (0.0, [])


def test_perfect_reciprocal_match_scores_100():
    slots = ((0, 600, 840),)
    me = person(
        offered={"py": 4},
        wanted={"react": 2},
        goals=["LEARN", "TEACH"],
        interests=[1, 2, 3],
        slots=slots,
        mode="ONLINE",
        commitment="REGULAR",
    )
    other = person(
        "b",
        offered={"react": 3},
        wanted={"py": 3},
        goals=["LEARN", "TEACH"],
        interests=[1, 2, 3],
        slots=slots,
        mode="ONLINE",
        commitment="REGULAR",
    )
    result = learning_match(me, other, NAMES)
    assert result.score == 100 and result.reciprocal
    texts = [r["text"] for r in result.reasons]
    assert "Can teach you React (advanced)" in texts and "Wants to learn Python from you" in texts
    assert "4 shared hours a week on Monday" in texts


def test_reciprocal_beats_one_way():
    me = person(offered={"py": 3}, wanted={"react": 2})
    one_way = learning_match(me, person("b", offered={"react": 3}), NAMES)
    both = learning_match(me, person("c", offered={"react": 3}, wanted={"py": 2}), NAMES)
    assert one_way.skill.score == 65 and both.skill.score == 100
    assert both.score > one_way.score and not one_way.reciprocal


def test_missing_data_is_neutral_and_explained():
    result = learning_match(person(wanted={"py": 1}), person("b", offered={"py": 1}), NAMES)
    assert result.goal.score == result.availability.score == result.preference.score == NEUTRAL
    assert result.score == pytest.approx(0.4 * 65 + 0.6 * NEUTRAL)
    assert "Weekly availability is not set yet" in [r["text"] for r in result.reasons]


def test_availability_overlap():
    a, b = ((0, 600, 720), (2, 600, 720)), ((0, 660, 780), (3, 600, 720))
    assert overlap_minutes(a, b) == {0: 60}
    assert availability(person(slots=a), person(slots=b)).score == pytest.approx(100 / 3)
    none = availability(person(slots=a), person(slots=((5, 0, 60),)))
    assert none.score == 0 and none.reasons == ("No shared free time yet",)
    # Slots that only touch do not overlap.
    assert overlap_minutes(((0, 600, 660),), ((0, 660, 720),)) == {}


def test_goals_learning_and_teaching_fit_together():
    learner, teacher = person(goals=["LEARN"]), person("b", goals=["TEACH"])
    assert shared_goals(learner, teacher).score == 100
    assert shared_goals(learner, person("c", goals=["HACKATHON"])).score == 0
    assert wanted_goal(person(goals=["BUILD"]), {"BUILD": 1.0}, "Fits").reasons == ("Fits",)


@pytest.mark.parametrize(
    "mine, theirs, same_campus, expected",
    [
        ("ONLINE", "ONLINE", False, 100),
        ("ONLINE", "FLEXIBLE", False, 100),
        ("ONLINE", "IN_PERSON", True, 0),
        ("IN_PERSON", "IN_PERSON", True, 100),
        ("IN_PERSON", "IN_PERSON", False, 20),
    ],
)
def test_meeting_mode(mine, theirs, same_campus, expected):
    other_college = 1 if same_campus else 2
    result = preferences(
        person(mode=mine, institution=1), person("b", mode=theirs, institution=other_college)
    )
    assert result.score == pytest.approx(expected)


def test_every_score_is_between_0_and_100():
    options = product(
        [{}, {"py": 1}, {"py": 4, "react": 2}],
        [{}, {"py": 4}, {"react": 1, "sql": 4}],
        [[], ["LEARN"], ["LEARN", "TEACH", "BUILD"]],
        [(), ((1, 0, 1439),)],
        ["", "ONLINE", "IN_PERSON"],
    )
    people = [
        person(i, offered=o, wanted=w, goals=g, slots=s, mode=m, interests=g)
        for i, (o, w, g, s, m) in enumerate(options)
    ]
    for a in people[::5]:
        for b in people[::7]:
            result = learning_match(a, b, NAMES)
            parts = [
                result.score,
                result.skill.score,
                result.goal.score,
                result.availability.score,
                result.preference.score,
            ]
            assert all(0 <= p <= 100 for p in parts)
