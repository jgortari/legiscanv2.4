# Reno Legislative Intelligence 2.4
Deploy separately from 2.2. Upload app.py, fiscal_tools.py, hearing_tools.py and requirements.txt to legiscan-v24 in your GitHub repository. In Streamlit Community Cloud select main and legiscan-v24/app.py. Configure secrets:
```toml
LEGISCAN_API_KEY = "replacement-key"
OPENAI_API_KEY = "replacement-key"
APP_PASSWORD = "your-password"
OPENAI_MODEL = "gpt-4.1-mini"
```
Never commit secrets. Rotate previously exposed credentials. Local launch: pip install -r requirements.txt; streamlit run app.py (set environment variables first).

Fiscal tab: select a bill, optionally upload official fiscal notes downloaded from NELIS, enter local assumptions, analyze, export Word. Manual five-year scenario exports Excel formulas. No automatic official note retrieval or OCR. Upload only authorized material. AI results require staff verification.

Special sessions: click Load available regular and special sessions and select a named session by ID. Historical comparison uses the same options. Monitoring baseline is not an alert. Metadata changes do not establish amendments. Local SQLite storage is not durable on Streamlit Cloud; CACHE_DB can point to a persistent mounted volume on another host. No automatic background monitoring. Existing 2.2 deployment data is not migrated.

Test: screen 2025 workers compensation, load 2025 special session, analyze 2027 SB55 with and without uploaded notes, verify fiscal scenario arithmetic, download Word/Excel, compare sessions, establish monitoring baseline. Python syntax checked; live APIs and Streamlit deployment not tested.

Hearing tab: upload UTF-8 TXT/SRT/VTT or text PDF, paste transcript, or retrieve English YouTube captions. Cloud IP blocking and missing captions are possible; manual fallback is supported. No automatic audio transcription. Select a bill or entire hearing and optionally enter a topic. Transcript is chunked; failed batches are reported. Exact excerpts are checked against source segments; synthesis and speaker attribution still need review. Follow-up uses extracted evidence, not the entire transcript. Hearing results are session-local, not written to SQLite. OpenAI receives transcript content. No additional LegiScan requests are needed for hearing analysis itself. Existing deployment caches are not migrated. Test manual transcript first, then a public hearing URL, then Word export. No live API tests performed.
