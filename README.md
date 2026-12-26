# AI News Daily

A phone app (PWA) that shows AI news. A script updates `news.json` every
morning at 8 AM IST, using GitHub Actions. Nothing needs to be updated by hand.

## Setup (one time, about 10 minutes)

1. Make a free account at github.com.
2. Create a **public** repository named `ai-news-app`. Upload every file in this
   folder, including the hidden `.github` folder.
3. Go to **Settings → Pages**. Under Source, choose "Deploy from a branch",
   then branch `main` and folder `/ (root)`. Save. Your site will be at
   `https://<your-username>.github.io/ai-news-app/`.
4. Go to **Settings → Actions → General**. Under "Workflow permissions", choose
   **Read and write permissions**. Save. (The bot needs this to save `news.json`.)
5. Go to the **Actions** tab, open "Daily AI news", and click **Run workflow**
   to test it. A green tick means it worked, and `news.json` will be updated.
6. On your Android phone, open the site in Chrome. Then Chrome menu (⋮) →
   **Add to Home screen**.

## Changing sources

Edit the `FEEDS` list at the top of `scripts/fetch_news.py`. A feed that fails
is skipped, and the others still run. Run the workflow by hand to check.

## Files

- `index.html`, `manifest.json`, `sw.js`, icons: the app itself
- `news.json`: today's stories (rewritten daily by the script)
- `scripts/fetch_news.py`: reads the RSS/Atom feeds and writes `news.json`
- `.github/workflows/daily-news.yml`: runs the script every day
