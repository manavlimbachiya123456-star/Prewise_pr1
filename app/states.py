NEW, QUALIFYING, SCORED = "New", "Qualifying", "Scored"
FOLLOW_UP, BOOKING, BOOKED = "Follow-up Sent", "Booking", "Meeting Booked"
REVIEW, HANDED, PARKED = "Human Review", "Handed Over", "Parked"
CLOSED, OPTED_OUT = "Closed", "Opted-out"

# A new reply from a lead may move most open states back to Qualifying.
ALLOWED = {
    NEW: {QUALIFYING, REVIEW, OPTED_OUT},
    QUALIFYING: {SCORED, REVIEW, OPTED_OUT},
    SCORED: {BOOKING, FOLLOW_UP, PARKED, REVIEW, OPTED_OUT},
    BOOKING: {BOOKED, QUALIFYING, REVIEW, OPTED_OUT, CLOSED},
    FOLLOW_UP: {QUALIFYING, REVIEW, OPTED_OUT, CLOSED},
    PARKED: {QUALIFYING, REVIEW, OPTED_OUT, CLOSED},
    BOOKED: {HANDED, REVIEW, OPTED_OUT, CLOSED},
    REVIEW: {HANDED, CLOSED, OPTED_OUT},
    HANDED: {CLOSED, OPTED_OUT},
    CLOSED: {OPTED_OUT},
    OPTED_OUT: set(),
}


class InvalidTransition(Exception):
    pass


def check(current, new):
    if current != new and new not in ALLOWED[current]:
        raise InvalidTransition(f"{current} -> {new} is not allowed")
