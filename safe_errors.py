from uuid import uuid4
import logging

logger = logging.getLogger("spot.security")


def format_error(error):
    reference = uuid4().hex

    if isinstance(error, PermissionError):
        message = "Access denied"
    elif isinstance(error, ValueError):
        message = "Invalid request"
    else:
        message = "Internal server error"

    logger.warning(
        "Request failed: reference=%s category=%s",
        reference,
        type(error).__name__
    )

    return {
        "message": message,
        "reference": reference
    }


if __name__ == "__main__":
    samples = [
        PermissionError("Internal authorization details"),
        ValueError("Internal validation details"),
        RuntimeError("Internal database configuration")
    ]

    for error in samples:
        response = format_error(error)

        assert str(error) not in str(response)
        print("PASS:", response["message"])

    print("\n3/3 error sanitization checks passed")
