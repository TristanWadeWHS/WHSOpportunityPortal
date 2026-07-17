import json
import os
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from google.oauth2 import service_account
from googleapiclient.discovery import build
from pydantic import BaseModel, Field, field_validator


app = FastAPI(title="WHS Opportunity Portal")

SHEET_TAB = "Opportunities"
SHEETS_SCOPE = ["https://www.googleapis.com/auth/spreadsheets"]
PACIFIC_TIME = ZoneInfo("America/Los_Angeles")

SERVICE_TYPES = {
    "Junk Removal",
    "Relocation Services",
    "Demo",
}


class Opportunity(BaseModel):
    client_name: str = Field(min_length=1, max_length=150)
    city: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(ge=0)
    phone: str = Field(min_length=1, max_length=50)
    service_type: str
    notes: str = Field(default="", max_length=2000)

    @field_validator("client_name", "city", "phone", "service_type", "notes")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("service_type")
    @classmethod
    def check_service_type(cls, value: str) -> str:
        if value not in SERVICE_TYPES:
            raise ValueError("Invalid service type.")
        return value


def get_google_sheets_service():
    raw_json = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")

    if not raw_json:
        raise HTTPException(
            status_code=500,
            detail="GOOGLE_SERVICE_ACCOUNT_JSON is missing in Vercel.",
        )

    try:
        service_account_info = json.loads(raw_json)
        credentials = service_account.Credentials.from_service_account_info(
            service_account_info,
            scopes=SHEETS_SCOPE,
        )

        return build(
            "sheets",
            "v4",
            credentials=credentials,
            cache_discovery=False,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="The Google service-account JSON is invalid.",
        ) from exc


@app.get("/", response_class=HTMLResponse)
def home():
    return HTMLResponse(INDEX_HTML)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/opportunities")
def save_opportunity(opportunity: Opportunity):
    spreadsheet_id = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")

    if not spreadsheet_id:
        raise HTTPException(
            status_code=500,
            detail="GOOGLE_SHEETS_SPREADSHEET_ID is missing in Vercel.",
        )

    created_at = datetime.now(PACIFIC_TIME).strftime("%m/%d/%Y %I:%M:%S %p")
    status = "New Opportunity"

    # Column order:
    # Created At, Client Name, City, Amount, Phone,
    # Service Type, Notes, Status
    row = [[
        created_at,
        opportunity.client_name,
        opportunity.city,
        float(opportunity.amount),
        opportunity.phone,
        opportunity.service_type,
        opportunity.notes,
        status,
    ]]

    try:
        sheets = get_google_sheets_service()

        response = (
            sheets.spreadsheets()
            .values()
            .append(
                spreadsheetId=spreadsheet_id,
                range=f"{SHEET_TAB}!A:H",
                valueInputOption="USER_ENTERED",
                insertDataOption="INSERT_ROWS",
                body={"values": row},
            )
            .execute()
        )

        return {
            "success": True,
            "message": "Opportunity saved successfully.",
            "created_at": created_at,
            "status": status,
            "updated_range": response.get("updates", {}).get("updatedRange"),
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                "Google Sheets rejected the request. Confirm that the sheet "
                "was shared with the service-account email as an Editor."
            ),
        ) from exc


INDEX_HTML = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>WHS Opportunity Portal</title>

  <style>
    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      padding: 24px;
      background: #f3f5f7;
      color: #17202a;
      font-family: Arial, Helvetica, sans-serif;
    }

    .portal {
      width: min(680px, 100%);
      margin: 30px auto;
      padding: 30px;
      background: white;
      border-radius: 16px;
      box-shadow: 0 12px 35px rgba(0, 0, 0, 0.08);
    }

    h1 {
      margin: 0 0 8px;
    }

    .subtitle {
      margin: 0 0 25px;
      color: #687180;
    }

    .fields {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }

    .full-width {
      grid-column: 1 / -1;
    }

    label {
      display: block;
      margin-bottom: 7px;
      font-weight: 700;
    }

    input,
    select,
    textarea {
      width: 100%;
      padding: 12px;
      border: 1px solid #cbd1d8;
      border-radius: 8px;
      font: inherit;
      background: white;
    }

    textarea {
      min-height: 125px;
      resize: vertical;
    }

    button {
      width: 100%;
      margin-top: 22px;
      padding: 14px;
      border: 0;
      border-radius: 9px;
      background: #17202a;
      color: white;
      font: inherit;
      font-weight: 700;
      cursor: pointer;
    }

    button:disabled {
      cursor: wait;
      opacity: 0.65;
    }

    #message {
      display: none;
      margin-top: 18px;
      padding: 13px;
      border-radius: 8px;
    }

    #message.success {
      display: block;
      color: #067647;
      background: #ecfdf3;
    }

    #message.error {
      display: block;
      color: #b42318;
      background: #fef3f2;
    }

    @media (max-width: 620px) {
      body {
        padding: 12px;
      }

      .portal {
        margin: 10px auto;
        padding: 21px;
      }

      .fields {
        grid-template-columns: 1fr;
      }

      .full-width {
        grid-column: auto;
      }
    }
  </style>
</head>

<body>
  <main class="portal">
    <h1>WHS Opportunity Portal</h1>
    <p class="subtitle">Enter a new sales opportunity.</p>

    <form id="opportunity-form">
      <div class="fields">
        <div>
          <label for="client_name">Client Name</label>
          <input id="client_name" name="client_name" type="text" required>
        </div>

        <div>
          <label for="city">City</label>
          <input id="city" name="city" type="text" required>
        </div>

        <div>
          <label for="amount">Amount</label>
          <input
            id="amount"
            name="amount"
            type="number"
            min="0"
            step="0.01"
            inputmode="decimal"
            required
          >
        </div>

        <div>
          <label for="phone">Phone Number</label>
          <input
            id="phone"
            name="phone"
            type="tel"
            inputmode="tel"
            required
          >
        </div>

        <div class="full-width">
          <label for="service_type">Service Type</label>
          <select id="service_type" name="service_type" required>
            <option value="">Select a service type</option>
            <option value="Junk Removal">Junk Removal</option>
            <option value="Relocation Services">Relocation Services</option>
            <option value="Demo">Demo</option>
          </select>
        </div>

        <div class="full-width">
          <label for="notes">Notes</label>
          <textarea
            id="notes"
            name="notes"
            placeholder="Add opportunity details..."
          ></textarea>
        </div>
      </div>

      <button id="save-button" type="submit">Save Opportunity</button>
      <div id="message" role="status"></div>
    </form>
  </main>

  <script>
    const form = document.getElementById("opportunity-form");
    const saveButton = document.getElementById("save-button");
    const message = document.getElementById("message");

    form.addEventListener("submit", async (event) => {
      event.preventDefault();

      saveButton.disabled = true;
      saveButton.textContent = "Saving...";
      message.className = "";
      message.style.display = "none";

      const payload = {
        client_name: form.client_name.value,
        city: form.city.value,
        amount: form.amount.value,
        phone: form.phone.value,
        service_type: form.service_type.value,
        notes: form.notes.value
      };

      try {
        const response = await fetch("/api/opportunities", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify(payload)
        });

        const result = await response.json();

        if (!response.ok) {
          throw new Error(result.detail || "Unable to save opportunity.");
        }

        message.textContent =
          `Saved as ${result.status} at ${result.created_at}.`;
        message.className = "success";

        form.reset();
      } catch (error) {
        message.textContent = error.message;
        message.className = "error";
      } finally {
        saveButton.disabled = false;
        saveButton.textContent = "Save Opportunity";
      }
    });
  </script>
</body>
</html>
"""
