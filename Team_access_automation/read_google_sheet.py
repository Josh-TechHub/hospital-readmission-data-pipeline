import os.path
import pickle

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Permission: read Google Sheets data only
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

# Google Sheet ID
SPREADSHEET_ID = "1nJoNkIBplWUcKEdMCvJVNsymCjN4f5C-EO5djEdViUI"

# Name of the response tab in Google Sheets
RANGE_NAME = "Team Registration!A:Z"

def connect_to_google_sheets():
    credentials = None

    # Reuse an existing login token if available
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            credentials = pickle.load(token)

    # Refresh or request Google authentication
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            credentials = flow.run_local_server(port=0)

        with open("token.pickle", "wb") as token:
            pickle.dump(credentials, token)

    return build("sheets", "v4", credentials=credentials)


def read_registrations():
    service = connect_to_google_sheets()

    result = service.spreadsheets().values().get(
        spreadsheetId=SPREADSHEET_ID,
        range=RANGE_NAME
    ).execute()

    rows = result.get("values", [])

    print(f"\nTotal rows retrieved: {len(rows)}")

    for row in rows:
        print(row)


if __name__ == "__main__":
    read_registrations()