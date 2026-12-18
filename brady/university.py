"""Genitopia University: pick a major, attend classes (with pop quizzes), graduate into better jobs."""
from __future__ import annotations

MAJORS = {  # name: (blurb, job it unlocks)
    "Business": ("Spreadsheets, synergy and suits", "Office manager ($110/shift)"),
    "Nursing": ("Bodies, bandages and bedside manner", "Nurse ($105/shift)"),
    "Aviation": ("Lift, drag and looking cool in sunglasses", "Air Force pilot ($130/shift)"),
}
TUITION = 150
CREDITS_TO_GRADUATE = 5

QUIZ = {
    "Business": [("Revenue minus costs equals...?", ["Profit", "Synergy", "Vibes"], 0),
                 ("A company's 'bottom line' is...", ["Net income", "Its rear end", "The office floor"], 0),
                 ("Supply goes down, demand stays the same. Price...", ["Goes up", "Goes down", "Takes a nap"], 0)],
    "Nursing": [("Which protects against STIs AND pregnancy?", ["Condoms", "Pulling out", "Morning-after pill"], 0),
                ("Normal adult resting heart rate is about...", ["60-100 bpm", "5 bpm", "300 bpm"], 0),
                ("First thing to do for a nosebleed?", ["Lean forward, pinch", "Lean back hard", "Sneeze"], 0)],
    "Aviation": [("Pulling back on the stick makes the plane...", ["Climb", "Dive", "Do a barrel roll"], 0),
                 ("The force that holds a plane up is...", ["Lift", "Drag", "Hope"], 0),
                 ("A 'runway' is for...", ["Takeoffs & landings", "Fashion shows", "Jogging"], 0)],
}


def enroll(gs, major: str) -> str | None:
    if gs.major:
        return f"You're already studying {gs.major}."
    if major in gs.degrees:
        return f"You already have a {major} degree!"
    if gs.money < TUITION:
        return f"Tuition is ${TUITION}."
    gs.money -= TUITION
    gs.major, gs.credits = major, 0
    gs.say(f"You enrolled in {major} at Genitopia University! {CREDITS_TO_GRADUATE} classes to graduate.")
    return None


def quiz_for(gs) -> tuple[str, list[str], int]:
    qs = QUIZ[gs.major]
    q, answers, right = qs[(gs.credits + gs.day) % len(qs)]
    order = list(range(len(answers)))
    gs.rng.shuffle(order)
    return q, [answers[i] for i in order], order.index(right)


def can_attend(gs) -> str | None:
    if not gs.major:
        return "Enroll in a major first."
    if gs.slot > 1:
        return "Classes are in the morning and afternoon."
    if gs.energy < 15:
        return "Too tired to focus. Sleep first."
    return None


def attend(gs, aced: bool) -> str | None:
    """Sit through a class. Acing the pop quiz earns a bonus credit."""
    err = can_attend(gs)
    if err:
        return err
    from .traits import get, train
    gain = 2 if aced else 1
    if get(gs, "smarts") >= 8 and not aced and gs.rng.random() < 0.4:
        gain = 2                                   # quick learners pick it up faster
    gs.credits += gain
    train(gs, "smarts", 3 if aced else 2)
    gs.adjust(energy=-15, mood=4 if aced else -2)
    gs.say("You aced the pop quiz! Double credit." if aced else "You sit through the lecture. One credit closer.")
    if gs.credits >= CREDITS_TO_GRADUATE:
        gs.degrees.append(gs.major)
        gs.say(f"You GRADUATED with a {gs.major} degree! Cap toss! You can now apply as "
               f"{MAJORS[gs.major][1].split(' (')[0].lower()}.")
        gs.adjust(mood=30)
        gs.major, gs.credits = "", 0
    gs.advance()
    return None
