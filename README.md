# Course Recommendation Agent

A beginner-friendly Python AI agent that creates a personalised, prerequisite-valid course sequence from a student's profile.

## What it does

1. Reads a student profile: background, goal, and known skills.
2. Uses deterministic Python logic to ensure every recommended course has its prerequisites met.
3. Uses Gemini (when configured) to write a concise, personalised reason for every course.
4. Returns an ordered JSON learning path.

The deterministic layer prevents an LLM from recommending a course before the learner is ready. If Gemini is unavailable or its free quota is reached, the program still produces a complete, local fallback result.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt
```

Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/). Then copy `.env.example` to a new file named `.env` and replace the placeholder with your key. The app loads `.env` automatically. Alternatively, set `$env:GEMINI_API_KEY="your_key"` in the current PowerShell session. The app uses `gemini-2.5-flash`; choose another currently available Gemini model in `app.py` if your account's free tier differs.

## Run

```bash
python app.py --student beginner_analyst
python app.py --student aspiring_ml --output sample_outputs/aspiring_ml.json
python app.py --student beginner_analyst --no-gemini
```

Available sample IDs: `beginner_analyst`, `python_beginner`, `career_switcher`, `aspiring_ml`.

## Web interface (Streamlit)

```bash
streamlit run streamlit_app.py
```

The page includes the four sample profiles and a form for entering a new student. Gemini is optional: uncheck **Use Gemini** to demonstrate the fully local fallback.

## GitHub and API keys

Never commit `.env`; it is excluded by `.gitignore`. Commit `.env.example`, the catalogue, profiles, sample outputs, and this README instead.

Anyone evaluating the repository can run it in either of two ways:

1. Copy `.env.example` to `.env`, add their own Gemini API key, then run the Gemini-enabled app.
2. Run the CLI with `--no-gemini`, or uncheck Gemini in the Streamlit UI. The deterministic fallback needs no key and still creates valid learning paths.

GitHub Pages cannot run Python, Streamlit, or safely store API keys, so do not use it for this project. If you want an optional live demo, deploy the Streamlit app to a Python-capable host such as Streamlit Community Cloud and add `GEMINI_API_KEY` through that host's secret settings—not in the GitHub repository.

## Project structure

```text
app.py                 Agent logic and CLI
streamlit_app.py       Optional web interface
data/catalogue.json    Eight courses with skill prerequisites
data/profiles.json     Four sample student profiles
sample_outputs/        Reproducible examples
```

## Design tradeoffs and limitations

- The small static catalogue keeps recommendations inspectable and reproducible within the challenge timeframe.
- Python decides eligibility and order; Gemini only personalises reasons. This is deliberately safer than asking an LLM to infer prerequisites.
- The current ranking uses simple goal-keyword matching. A production version would add course ratings, learner time availability, assessment scores, and feedback-based ranking.
- Gemini free-tier quotas and available model names can change. The fallback mode guarantees a demo even without an API key.
