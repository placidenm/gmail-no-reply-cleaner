# Gmail No-Reply Cleaner Agent

A local Python agent that keeps your Gmail inbox clean by moving received emails that you have not replied to after 5 days into a dedicated Gmail label/folder.

> Gmail uses labels instead of traditional folders. This agent applies a label and removes the email thread from the Inbox, which makes it behave like moving the email into a folder.

## What It Does

Every time the script runs, it will:

1. Search Gmail Inbox threads older than 5 days.
2. Check whether you replied after the latest incoming message.
3. If you did not reply, apply a label such as `No Reply Sent - Over 5 Days`.
4. Remove the thread from the Inbox.
5. Leave the message safely stored in Gmail under the label.

It does **not** delete emails.

## Project Structure

```text
.gmail-no-reply-cleaner/
├── gmail_cleaner.py
├── config.example.json
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

## Requirements

- Python 3.10 or newer
- Gmail account
- Google Cloud project
- Gmail API enabled
- OAuth Desktop App credentials

## Step 1: Create a Google Cloud Project

1. Go to Google Cloud Console.
2. Create a new project named:

```text
Gmail No-Reply Cleaner Agent
```

3. Make sure that project is selected.

## Step 2: Enable Gmail API

1. Go to **APIs & Services**.
2. Click **Library**.
3. Search for:

```text
Gmail API
```

4. Click **Enable**.

## Step 3: Configure Google Auth Platform

If Google says **Google Auth Platform not configured yet**, do this first:

1. Go to **APIs & Services > OAuth consent screen**.
2. Select **External**.
3. Click **Create**.
4. Fill in the required fields:

```text
App name: Gmail No-Reply Cleaner Agent
User support email: your Gmail address
Developer contact email: your Gmail address
```

5. Click **Save and Continue**.
6. On **Scopes**, click **Save and Continue**.
7. On **Test users**, add your Gmail address.
8. Click **Save and Continue**.
9. Click **Back to Dashboard**.

## Step 4: Create OAuth Client ID

1. Go to **APIs & Services > Credentials**.
2. Click **Create Credentials**.
3. Select **OAuth client ID**.
4. Application type:

```text
Desktop app
```

5. Name it:

```text
Gmail Cleaner Local Agent
```

6. Click **Create**.
7. Download the JSON file.
8. Rename it:

```text
credentials.json
```

9. Place it in the project folder.

Do **not** upload `credentials.json` to GitHub.

## Step 5: Install the Project

Clone or download this project, then open PowerShell or terminal inside the project folder.

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate it on macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

## Step 6: Create Your Config File

Copy the example config:

```powershell
copy config.example.json config.json
```

On macOS/Linux:

```bash
cp config.example.json config.json
```

Edit `config.json`:

```json
{
  "my_email": "your_email@gmail.com",
  "label_name": "No Reply Sent - Over 5 Days",
  "older_than_days": 5,
  "max_threads": 100,
  "archive_after_labeling": true,
  "dry_run": true
}
```

Keep `dry_run` set to `true` for your first test.

## Step 7: Run the Agent Manually

```powershell
python gmail_cleaner.py
```

The first run opens a browser window asking you to sign in and approve Gmail access.

After the first successful login, the script creates a local `token.json` file. Do **not** upload `token.json` to GitHub.

## Step 8: Review Dry Run Output

With `dry_run` set to `true`, the script will only show which threads it would move. It will not modify your Gmail.

Once the output looks correct, edit `config.json`:

```json
"dry_run": false
```

Run again:

```powershell
python gmail_cleaner.py
```

## Step 9: Schedule It Daily on Windows

Open **Task Scheduler**.

Create a Basic Task:

```text
Name: Gmail No-Reply Cleaner Agent
Trigger: Daily
Time: 7:00 AM
Action: Start a program
```

Program/script:

```text
C:\path\to\project\.venv\Scripts\python.exe
```

Arguments:

```text
C:\path\to\project\gmail_cleaner.py
```

Start in:

```text
C:\path\to\project
```

## Step 10: Recommended GitHub Setup

Before pushing to GitHub, make sure these files are not included:

```text
credentials.json
token.json
config.json
.venv/
```

They are already included in `.gitignore`.

## Security Notes

- This project uses Gmail modify access because it needs to apply labels and remove messages from the Inbox.
- The script runs locally on your machine.
- Your OAuth token is stored locally in `token.json`.
- Never commit `credentials.json`, `token.json`, or `config.json` to GitHub.

## Troubleshooting

### Google Auth Platform not configured

Configure the OAuth consent screen first, then return to Credentials and create the OAuth Client ID.

### Access blocked: app has not completed verification

Add your Gmail account under **Test users** in the OAuth consent screen.

### Gmail API has not been used in project

Go to **APIs & Services > Library**, search for Gmail API, and enable it.

### Script finds no messages

Check:

- You have messages in your Inbox older than the configured number of days.
- Your Gmail address in `config.json` is correct.
- `dry_run` is enabled while testing.

## License

MIT License
