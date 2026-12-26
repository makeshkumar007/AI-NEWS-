# AI செய்திகள் (PWA)

ஒரு Android போன் ஆப் (PWA). GitHub Actions மூலம் `news.json` ஒவ்வொரு நாளும்
காலை 8 மணிக்கு (IST) தானாகப் புதுப்பிக்கப்படும். கையால் எதுவும் மாற்ற வேண்டியதில்லை.

## அமைப்பு (ஒரு முறை, சுமார் 10 நிமிடம்)

1. github.com-இல் இலவச கணக்கு உருவாக்குங்கள்.
2. **Public** repository உருவாக்குங்கள், பெயர் `ai-news-app`. இந்தக் கோப்புறையில் உள்ள
   எல்லா கோப்புகளையும் upload செய்யுங்கள், மறைவாக உள்ள `.github` கோப்புறை உட்பட.
3. **Settings → Pages** → Source: "Deploy from a branch", branch `main`, folder `/ (root)`.
   Save. தளம் இங்கே இருக்கும்: `https://<உங்கள்-username>.github.io/ai-news-app/`
4. **Settings → Actions → General** → "Workflow permissions" → **Read and write permissions**.
   Save செய்யுங்கள். (bot `news.json`-ஐ சேமிக்க இது தேவை.)
5. **Actions** tab → "Daily AI news" → **Run workflow** கொடுத்துச் சோதியுங்கள். பச்சை tick
   வந்தால் சரியாக வேலை செய்கிறது.
6. Android போனில் Chrome-இல் தளத்தைத் திறக்கவும். Chrome மெனு (⋮) → **Add to Home screen**.

## தமிழில் செய்திகள் (விருப்பம்)

- இடைமுகம் (பொத்தான்கள், எழுத்துகள்) ஏற்கனவே தமிழில் உள்ளது.
- ஒவ்வொரு நாளும் வரும் செய்தித் தலைப்புகளும் சுருக்கங்களும் Google Translate மூலம் தமிழுக்கு மாறும்:
  1. [Google Cloud Console](https://console.cloud.google.com) → புதிய project உருவாக்குங்கள்.
  2. **Billing** ஒன்றை இணைக்குங்கள் (அட்டை தேவை). மாதம் 500,000 எழுத்துகள் வரை இலவசம்;
     இந்த ஆப்புக்கு ஒரு மாதம் சுமார் 100,000 எழுத்துகள் மட்டுமே ஆகும்.
  3. **APIs & Services → Library** → "Cloud Translation API" → **Enable**.
  4. **APIs & Services → Credentials** → **Create credentials → API key**. விருப்பமாக key-ஐ
     "Cloud Translation API" மட்டும் பயன்படுத்தும்படி கட்டுப்படுத்துங்கள்.
  5. GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**.
     பெயர்: `GOOGLE_TRANSLATE_API_KEY`, மதிப்பு: அந்த API key.
- Key இல்லையென்றால் உரை ஆங்கிலத்தில் வரும்; மற்றவை எல்லாம் வேலை செய்யும்.
- சில நிறுவனப் பெயர்கள் (எ.கா. Gemini) தமிழ் எழுத்தில் மாறலாம்.

## மூலங்களை மாற்ற

`scripts/fetch_news.py`-இன் மேலே உள்ள `FEEDS` பட்டியலைத் திருத்துங்கள். வேலை செய்யாத feed
தவிர்க்கப்படும்; மற்றவை தொடர்ந்து ஓடும். சரிபார்க்க Workflow-ஐ கையால் ஓட்டுங்கள்.

## கோப்புகள்

- `index.html`, `manifest.json`, `sw.js`, icons: ஆப்பின் கோப்புகள்
- `news.json`: இன்றைய செய்திகள் (script தினமும் மீண்டும் எழுதும்)
- `scripts/fetch_news.py`: RSS/Atom feeds-ஐப் படித்து `news.json` எழுதும்
- `.github/workflows/daily-news.yml`: தினமும் script-ஐ ஓட்டும்
