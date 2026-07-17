# WHS Opportunity Portal

A simple Python/FastAPI website that runs on Vercel and adds new opportunities to the `Opportunities` tab in the **Open Opportunities** Google Sheet.

## Files

- `app.py` — website, Python API, validation, timestamp, and Google Sheets append
- `requirements.txt` — Python packages
- `.gitignore` — prevents credentials from being committed
- `.env.example` — required environment-variable names

## Google Sheet column order

The `Opportunities` tab must use this order:

1. Created At
2. Client Name
3. City
4. Amount
5. Phone
6. Service Type
7. Notes
8. Status

The Python application automatically generates:

- Created At — Pacific Time
- Status — New Opportunity

## Required Vercel environment variables

Create these exact variable names:

### GOOGLE_SERVICE_ACCOUNT_JSON

Open the downloaded Google service-account JSON key file and copy everything, including the opening and closing curly brackets. Paste the complete JSON as the value.

### GOOGLE_SHEETS_SPREADSHEET_ID

Copy the spreadsheet ID from the Google Sheet URL.

Example:

`https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`

Only copy the portion between `/d/` and `/edit`.

## Required Google Sheet permission

Open the service-account JSON file and locate:

`client_email`

Copy that email address and share the **Open Opportunities** Google Sheet with it as an Editor.

## Deploy through GitHub and Vercel

1. Upload these files to a GitHub repository.
2. Import or connect the repository in Vercel.
3. Add the two environment variables.
4. Redeploy the Vercel project.
5. Open the Vercel URL.
6. Submit a test opportunity.
7. Confirm that a new row appears in the `Opportunities` tab.

## Important security note

Never upload the downloaded Google JSON key file to GitHub.
