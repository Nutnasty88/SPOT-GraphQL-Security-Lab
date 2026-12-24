def update_visibility(viewer, record, visibility):

    if viewer is None or viewer != record["owner"]:
        raise PermissionError("Access denied")

    if visibility not in ("public", "friends", "private"):
        raise ValueError("Invalid visibility")

    return {
        **record,
        "visibility": visibility
    }


if __name__ == "__main__":
    original = {
        "owner": "alice",
        "activity": "Running",
        "visibility": "public"
    }

    updated = update_visibility(
        "alice", original, "private"
    )

    assert updated["visibility"] == "private"
    print("PASS: Authorized update")

    assert original["visibility"] == "public"
    print("PASS: Original record preserved")

    assert updated["owner"] == original["owner"]
    print("PASS: Ownership preserved")

    print("\n3/3 data integrity checks passed")
