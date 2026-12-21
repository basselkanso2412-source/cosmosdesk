# PhilosophyDesk

A sister site to CosmosDesk: the big questions of philosophy, explained clearly and fairly, in a light theme built for reading.

Sections: Today (daily quote, question and thought experiment), Big Questions (main positions with the case for and against), Thinkers, Thought Experiments, Fallacies, Timeline, Glossary, Reading List, a "Which thinker are you?" quiz, and an AI tutor.

## Run locally

```bash
cd philosophydesk
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...   # only needed for "Ask a Tutor"
python app.py                  # http://localhost:5050
```

## Deploy

Create a separate Vercel project with **Root Directory** set to `philosophydesk` and add `ANTHROPIC_API_KEY` as an environment variable.

Content lives in `questions_data.py` and `library_data.py`.
