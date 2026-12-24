def can_view(viewer, owner, visibility, friends):
    if visibility not in ("public", "friends", "private"):
        return False

    if viewer is not None and viewer == owner:
        return True

    if visibility == "public":
        return True

    if visibility == "friends":
        return viewer is not None and viewer in friends

    return False


if __name__ == "__main__":
    cases = [
        ("alice", "alice", "private", [], True),
        ("bob", "alice", "private", [], False),
        ("bob", "alice", "friends", ["bob"], True),
        ("charlie", "alice", "friends", ["bob"], False),
        (None, "alice", "public", [], True),
        (None, "alice", "private", [], False),
        ("bob", "alice", "unknown", [], False),
    ]

    for viewer, owner, visibility, friends, expected in cases:
        actual = can_view(viewer, owner, visibility, friends)
        assert actual == expected
        print(f"PASS: {viewer} / {visibility} / allowed={actual}")

    print(f"\n{len(cases)}/{len(cases)} policy tests passed")
