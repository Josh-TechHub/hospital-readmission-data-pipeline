
import re
import secrets
import string
from pathlib import Path

from generate_sql import get_registrations, create_username, quote_identifier
from check_snowflake_users import connect_to_snowflake, get_existing_users

ROLE = "AMDORE_READMISSION_DEV_ROLE"
WAREHOUSE = "AMDORE_READMISSION_WH"

from datetime import datetime

OUTPUT_FILE = (
    Path(__file__).parent
    / f"team_login_details_{datetime.now():%Y%m%d_%H%M%S}.txt"
)


def generate_temporary_password():
    """Generate one strong temporary password for the batch."""
    characters = string.ascii_letters + string.digits + "!@#$%&*"
    required = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&*")
    ]
    required += [secrets.choice(characters) for _ in range(24)]
    secrets.SystemRandom().shuffle(required)
    return "".join(required)


def provision_users():
    registrations = get_registrations()
    existing_users = get_existing_users()

    connection = connect_to_snowflake()
    cursor = connection.cursor()

    created = []
    reset = []
    credentials = []

    seen_emails = set()
    seen_usernames = set()

    try:
        for person in registrations:
            name = person["name"]
            email = person["email"]
            preferred = person["preferred_username"]

            if not name or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+", email
            ):
                print(f"Skipped invalid registration: {email or name}")
                continue

            username = create_username(preferred, email)

            if not username:
                continue

            if email in seen_emails or username in seen_usernames:
                print(f"Duplicate registration skipped: {email}")
                continue

            seen_emails.add(email)
            seen_usernames.add(username)

            if username in existing_users:
                user_status = existing_users[username]

                # Only reset accounts that have never logged in
                # and are still required to change their password.
                if (
                    user_status["must_change_password"]
                    and user_status["last_success_login"] is None
                ):
                    password = generate_temporary_password()

                    cursor.execute(
                        f"ALTER USER {quote_identifier(username)} "
                        "SET PASSWORD = %s MUST_CHANGE_PASSWORD = TRUE",
                        (password,)
                    )

                    reset.append((name, email, username, password))
                    credentials.append((name, email, username, password))

                    print(f"Temporary password reset: {username}")

                else:
                    print(f"Protected active account: {username}")

                continue

            password = generate_temporary_password()
            create_sql = f"""
                CREATE USER {quote_identifier(username)}
                PASSWORD = %s
                EMAIL = %s
                MUST_CHANGE_PASSWORD = TRUE
                DEFAULT_ROLE = '{ROLE}'
                DEFAULT_WAREHOUSE = '{WAREHOUSE}'
            """

            cursor.execute(create_sql, (password, email))

            # Record credentials immediately after successful account creation.
            created.append((name, email, username, password))
            credentials.append((name, email, username, password))

            cursor.execute(
                f"GRANT ROLE {quote_identifier(ROLE)} "
                f"TO USER {quote_identifier(username)}"
            )

            print(f"Created: {username}")

        connection.commit()

    except Exception:
        connection.rollback()

        # Preserve credentials for operations that already succeeded.
        if credentials:
            with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
                file.write("AMDORE ANALYTICS - TEMPORARY LOGIN DETAILS\n")
                file.write("Change your password immediately after first login.\n\n")

                for name, email, username, password in credentials:
                    file.write(
                        f"Name: {name}\n"
                        f"Email: {email}\n"
                        f"Username: {username}\n"
                        f"Temporary password: {password}\n\n"
                    )

        raise

    finally:
        cursor.close()
        connection.close()

    # Save each applicant's credentials in the timestamped file.
    if credentials:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
            file.write("AMDORE ANALYTICS - TEMPORARY LOGIN DETAILS\n")
            file.write("Change your password immediately after first login.\n\n")

            for name, email, username, password in credentials:
                file.write(
                    f"Name: {name}\n"
                    f"Email: {email}\n"
                    f"Username: {username}\n"
                    f"Temporary password: {password}\n\n"
                )


    print("\n========== PROVISIONING SUMMARY ==========")
    print(f"Registrations retrieved: {len(registrations)}")
    print(f"Accounts created: {len(created)}")
    print(f"Accounts reset: {len(reset)}")

    if credentials:
        print(f"Login details saved: {OUTPUT_FILE}")
    else:
        print("No new or reset credentials generated.")

if __name__ == "__main__":
    provision_users()
