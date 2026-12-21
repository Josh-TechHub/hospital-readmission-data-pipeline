
import re
from pathlib import Path

from check_snowflake_users import get_existing_users

from read_google_sheet import (
    connect_to_google_sheets,
    SPREADSHEET_ID,
    RANGE_NAME
)

# Snowflake access configuration
ROLE = "AMDORE_READMISSION_DEV_ROLE"
WAREHOUSE = "AMDORE_READMISSION_WH"

OUTPUT_FILE = Path(__file__).parent / "generated_users.sql"


def quote_identifier(value):
    """Safely quote a Snowflake identifier."""
    return '"' + value.replace('"', '""') + '"'


def quote_string(value):
    """Safely quote a SQL text value."""
    return "'" + value.replace("'", "''") + "'"


def create_username(preferred_username, email):
    """Generate a valid Snowflake username."""
    candidate = preferred_username.strip() or email.split("@")[0]

    username = re.sub(r"[^A-Za-z0-9_]", "_", candidate)
    username = username.strip("_").upper()

    if not username:
        return None

    if username[0].isdigit():
        username = "TEAM_" + username

    return username[:255]


def get_registrations():
    """Retrieve registration records from Google Sheets."""
    service = connect_to_google_sheets()

    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=RANGE_NAME
    ).execute()

    rows = result.get("values", [])

    if len(rows) < 2:
        return []

    headers = [header.strip().lower() for header in rows[0]]

    try:
        name_col = headers.index("full name")
        email_col = headers.index("email address")
    except ValueError:
        raise ValueError(
            f"Required columns not found. Available headers: {headers}"
        )

    username_col = (
        headers.index("preferred snowflake username")
        if "preferred snowflake username" in headers
        else None
    )

    registrations = []

    for row in rows[1:]:
        name = row[name_col].strip() if len(row) > name_col else ""
        email = row[email_col].strip().lower() if len(row) > email_col else ""

        preferred = (
            row[username_col].strip()
            if username_col is not None and len(row) > username_col
            else ""
        )

        registrations.append({
            "name": name,
            "email": email,
            "preferred_username": preferred
        })

    return registrations


def generate_sql():
    # Retrieve registrations and existing Snowflake users.
    registrations = get_registrations()
    existing_users = get_existing_users()

    sql_statements = [
        "-- Generated Snowflake team user provisioning script",
        "-- Review this file before executing it.",
        ""
    ]

    seen_emails = set()
    seen_usernames = set()

    valid_count = 0
    existing_count = 0
    duplicate_count = 0
    invalid_count = 0

    for person in registrations:
        name = person["name"]
        email = person["email"]
        preferred = person["preferred_username"]

        # Validate registration details.
        if not name or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        ):
            print(f"Skipped invalid registration: {email or name}")
            invalid_count += 1
            continue

        username = create_username(preferred, email)

        if not username:
            print(f"Skipped invalid username: {email}")
            invalid_count += 1
            continue

        # Check whether the username already exists in Snowflake.
        if username.upper() in existing_users:
            print(f"Skipped existing Snowflake user: {username}")
            existing_count += 1
            continue

        # Check duplicates within Google Sheets.
        if email in seen_emails or username in seen_usernames:
            print(f"Skipped duplicate registration: {email}")
            duplicate_count += 1
            continue

        seen_emails.add(email)
        seen_usernames.add(username)

        # Generate Snowflake provisioning commands.
        sql_statements.extend([
            f"-- Registered team member: {name}",
            (
                f"CREATE USER IF NOT EXISTS "
                f"{quote_identifier(username)} "
                f"EMAIL = {quote_string(email)};"
            ),
            (
                f"GRANT ROLE {quote_identifier(ROLE)} "
                f"TO USER {quote_identifier(username)};"
            ),
            (
                f"ALTER USER {quote_identifier(username)} SET "
                f"DEFAULT_ROLE = {quote_string(ROLE)} "
                f"DEFAULT_WAREHOUSE = {quote_string(WAREHOUSE)};"
            ),
            ""
        ])

        valid_count += 1

    OUTPUT_FILE.write_text(
        "\n".join(sql_statements),
        encoding="utf-8"
    )

    print("\n========== GENERATION SUMMARY ==========")
    print(f"Registrations retrieved: {len(registrations)}")
    print(f"Valid registrations processed: {valid_count}")
    print(f"Existing Snowflake users skipped: {existing_count}")
    print(f"Duplicate registrations skipped: {duplicate_count}")
    print(f"Invalid registrations skipped: {invalid_count}")
    print(f"SQL file generated: {OUTPUT_FILE}")


if __name__ == "__main__":
    generate_sql()
