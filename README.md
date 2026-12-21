# Jobify

## Accounts and roles

The portal uses Django's built-in user authentication and password hashing.
New registrations are assigned to the `Job Seekers` group. Recruiter access is
restricted to the `Recruiters` group and Django staff/superuser accounts.

The account migration imports existing customer accounts, hashes their stored
passwords, and preserves their profile, job, and saved-job relationships. The
existing `admin` customer is assigned to `Recruiters`. Existing Django accounts
keep their existing Django password. To grant recruiter access to another
account, sign in to Django admin as a superuser and assign it to the
`Recruiters` group.

Apply database migrations from the repository root:

```powershell
.\myenv\Scripts\python.exe .\jobify\manage.py migrate
```

Create a Django superuser if you do not already have one:

```powershell
.\myenv\Scripts\python.exe .\jobify\manage.py createsuperuser
```

## Run the Streamlit hiring dashboard

The dashboard runs alongside the Django site and reads its job listings from
the same SQLite database. It is read-only and refreshes its data every minute.

From the repository root, install the dependencies and start Django:

```powershell
.\myenv\Scripts\python.exe -m pip install -r requirements.txt
.\myenv\Scripts\python.exe .\jobify\manage.py runserver
```

In a second terminal, start Streamlit:

```powershell
.\myenv\Scripts\python.exe -m streamlit run .\streamlit_app.py
```

Open the Streamlit URL shown in the terminal (by default,
`http://localhost:8501`). The hiring dashboard link on the Django admin
homepage opens this app.

## Run the job-seeker chatbot

The chatbot uses Ollama locally. Install Ollama for Windows from
<https://ollama.com/download/windows>, then download the configured
Qwen2.5 1.5B model (about 986 MB):

```powershell
ollama pull qwen2.5:1.5b
```

Keep Ollama running, then start the Django server using the command above and
sign in with a job-seeker account. The assistant appears on the job-seeker
dashboard. It uses Django ORM filters for job and application retrieval;
conversation history is private to the signed-in user and can be cleared from
the chat.

The model and local service URL can be changed with `JOBIFY_OLLAMA_MODEL` and
`JOBIFY_OLLAMA_URL`. For example:

```powershell
$env:JOBIFY_OLLAMA_MODEL = "qwen2.5:1.5b"
$env:JOBIFY_OLLAMA_URL = "http://127.0.0.1:11434"
```

Set these variables in the same terminal before starting Django. The default
model tag is listed in the [Ollama Qwen2.5 library](https://ollama.com/library/qwen2.5).