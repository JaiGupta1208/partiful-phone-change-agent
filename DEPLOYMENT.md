# Deploy the Partiful Agent

## 1. Test locally

From PowerShell in this folder:

```powershell
python -m pip install -r requirements.txt
$env:ANTHROPIC_API_KEY="PASTE_YOUR_KEY_HERE"
streamlit run app.py
```

Before publishing, also run:

```powershell
python policy_tests.py
python test_runner_strict.py
```

Do not save the API key in any source-code file.

## 2. Push to GitHub with PowerShell

Create a new **public** repository on GitHub named, for example:

`partiful-phone-change-agent`

When creating it, do not add a README, .gitignore, or license because those files are already included here.

Then run these commands from this project folder. Replace the URL with the URL of your new repository:

```powershell
git init
git branch -M main
git add .
git commit -m "Add Partiful phone-number-change MVP"
git remote add origin https://github.com/YOUR-USERNAME/partiful-phone-change-agent.git
git push -u origin main
```

If Git asks you to sign in, complete the browser sign-in flow. If `git` is not installed, use the browser-upload method described below.

### Browser-upload alternative

1. Open the new GitHub repository.
2. Select **Add file → Upload files**.
3. Drag all files and the `fixtures` folder from this project folder into the upload area.
4. Confirm that `app.py`, `agent.py`, `requirements.txt`, and the complete `fixtures/` folder are present.
5. Commit directly to `main`.

Never upload `.streamlit/secrets.toml`, an API key, or a `.env` file.

## 3. Deploy on Streamlit Community Cloud

1. Sign in to Streamlit Community Cloud using GitHub.
2. Select **Create app**.
3. Choose your GitHub repository and the `main` branch.
4. Set the entrypoint file to `app.py`.
5. Open **Advanced settings**.
6. Select Python 3.11 or 3.12.
7. In **Secrets**, paste:

```toml
ANTHROPIC_API_KEY = "PASTE_YOUR_KEY_HERE"
```

Optional model override:

```toml
ANTHROPIC_MODEL = "YOUR_WORKING_MODEL_ID"
```

8. Select **Deploy**.

After deployment, test the public `streamlit.app` link in an incognito window.

## 4. Final deployment smoke test

Run these paths in the deployed app:

### Self-service route

- Say that you can still receive texts on the old number.
- Confirm that the self-service link is shown and no account action occurs.

### Happy path

- Old number: `+1-555-014-3322`
- New number: `+1-555-889-2041`
- OTP: `482913`
- ID fixture: `id_clean_match`
- Final confirmation: `YES`

Confirm that the System Actions tab prints the simulated API call and that the Internal Board displays `committed`.

### Escalation path

Use `id_gray_zone` and confirm that the case is escalated, never committed.

## Important MVP deployment limitation

The case board and audit log use local JSON files. On Streamlit Community Cloud, this storage is temporary and can reset when the app restarts or redeploys. This is acceptable for the take-home demo; production would use durable database storage.
