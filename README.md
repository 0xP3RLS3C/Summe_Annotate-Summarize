# סיכום הרצאה

Record a lecture, transcribe it with tinyasr in the browser, then clean and summarize the Hebrew transcript.

## Local run

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open http://localhost:8501. Microphone recording works on localhost.

The idle page is Summe. Tap her to record, upload a recording, or paste a transcript. After the transcript exists, the page asks for the course name and key terms, then cleans and summarizes.

After cleanup and summary, the page can download a PDF of the summary, a plain-text copy of the cleaned lecture, and the Markdown notes.

To keep the Gemini key off the page, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put the real key there. Without a server key, a quiet local key field appears after Summe is tapped.

## Deploy

The hosted app must use HTTPS so the browser allows the microphone.

1. Put the code in a GitHub repository. Do not commit `.streamlit/secrets.toml` or an API key.
2. Deploy `app.py` on a host that runs Streamlit, with Python 3.12.
3. Set these secrets on the host:

```toml
GEMINI_API_KEY = "your-key"
APP_PASSWORD = "a-password-you-share-with-users"
```

`GEMINI_API_KEY` stays on the server, so users are not asked for a key. `APP_PASSWORD` keeps a public link from spending that key without the password.

The speech model is loaded in the browser from the public tinyasr files. The large model files do not need to be stored on the host.
