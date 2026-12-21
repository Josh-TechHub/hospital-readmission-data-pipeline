
from pathlib import Path
import yaml
import snowflake.connector



def connect_to_snowflake():
    # Reusing the existing dbt profile for the Snowflake account
    # and warehouse, without using its personal credentials.
    profiles_path = Path.home() / ".dbt" / "profiles.yml"

    with open(profiles_path, "r", encoding="utf-8") as file:
        profiles = yaml.safe_load(file)

    profile = profiles["hospital_readmission_pipeline"]
    config = profile["outputs"][profile["target"]]

    # Locate the portal's private RSA key.
    private_key_path = Path(__file__).parent / "snowflake_private_key.pem"

    # Authenticate using the dedicated portal service identity.
    connection = snowflake.connector.connect(
        account=config["account"],
        user="AMDOR_PORTAL_SERVICE",
        private_key_file=str(private_key_path),
        warehouse=config["warehouse"],
        role="AMDOR_PORTAL_ADMIN_ROLE"
    )

    return connection


def get_existing_users():
    connection = connect_to_snowflake()

    try:
        cursor = connection.cursor()
        cursor.execute("SHOW USERS")

        columns = [column[0].lower() for column in cursor.description]

        name_index = columns.index("name")
        password_index = columns.index("must_change_password")
        login_index = columns.index("last_success_login")

        existing_users = {}

        for row in cursor.fetchall():
            username = row[name_index].upper()

            existing_users[username] = {
                "must_change_password": row[password_index],
                "last_success_login": row[login_index]
            }

        print(f"Snowflake connection successful.")
        print(f"Existing Snowflake users: {len(existing_users)}")

        return existing_users

    finally:
        connection.close()


if __name__ == "__main__":
    users = get_existing_users()

    print("\nExisting usernames:")
    for username in sorted(users):
        print(username)
