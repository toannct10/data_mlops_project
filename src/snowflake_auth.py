"""One place that decides how runtime processes authenticate to Snowflake."""

import os


def credentials():
    """Key-pair authentication when a key file is configured, otherwise a password."""
    key_file = os.getenv("SNOWFLAKE_PRIVATE_KEY_FILE", "").strip()
    if key_file:
        return {"private_key_file": key_file}
    return {"password": os.environ["SNOWFLAKE_PASSWORD"]}


def configured():
    return bool(os.getenv("SNOWFLAKE_PRIVATE_KEY_FILE") or os.getenv("SNOWFLAKE_PASSWORD"))
