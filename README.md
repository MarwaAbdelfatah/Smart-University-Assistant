# Smart University Assistant

## Run the local web app

1. Keep your existing `.env` and add staff-only settings to it:

   ```text
   STAFF_USERNAME=staff
   STAFF_PASSWORD=choose-a-long-unique-password
   FLASK_SECRET_KEY=paste-a-random-secret-here
   ```

   Generate a session secret locally with:

   ```powershell
   .\venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
   ```

   Do not replace your existing `OPENAI_API_KEY` or `OPENAI_MODEL`. `.env` is ignored by Git.

2. Install the web app dependencies:

   ```powershell
   .\venv\Scripts\python.exe -m pip install Flask waitress
   ```

3. Start the app from the project directory:

   ```powershell
   .\venv\Scripts\python.exe assistant2.py
   ```

4. Open <http://127.0.0.1:8000> and sign in with `STAFF_USERNAME` and `STAFF_PASSWORD`.

The server listens on this computer only. Do not expose this version to the internet or the university network; it uses one shared staff login and has not been configured for public deployment.
