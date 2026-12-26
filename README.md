# AI Audit & Quote Copilot

Turns a client's message and website into a proposal at Cynbit's published prices, ready for a person to approve. It understands English, Hindi and Hinglish.

Made by Soham Wadekar for Cynbit's AI/ML Engineer Intern task. This is a concept, not an official Cynbit product.

[Opportunity report](docs/opportunity-report.pdf) · [Technical report](docs/technical-report.pdf)

## Results

Scored once on 98 inquiries the system had never seen:

| | Score |
|---|---|
| Right package | **93.9%** (95% range: 88.8% to 98.0%) |
| Right when it decides without a person | **98.9%** |
| Mistakes passed to a person | 5 of 6 |

The first round scored only 82.7%. The technical report explains what went wrong and what fixed it. All inquiries are synthetic and AI-written, because Cynbit's real leads are private, so real messages may score lower.

## Run it

You need Python 3.12 and Chrome or Edge.

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

It works without an API key, using the trained model, rules and measured website checks. To add Claude for reading messages, reviewing screenshots and writing:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

## Try this first

1. Choose **Saree shop in Hinglish**, then **Prepare quote**. The total is from ₹27,998. The payment gateway is not charged twice.
2. Choose **Old shop website** to see the website check find faults planted in a fictional shop.
3. Open **Test results** to see where the system goes wrong.

## How it works

```mermaid
flowchart LR
  A[Message or PDF] --> B[Read details]
  B --> D[Trained model + rules]
  W[Website] --> C[Measure in Chrome]
  C --> S[5 specialist agents] --> L[Lead agent]
  D --> P[Fixed price list]
  P --> T[Draft proposal]
  L --> T
  T --> H[Person approves]
  H -. corrections .-> D
```

AI reads and writes. Code sets every price.

## Code

| Path | What it does |
|---|---|
| `copilot/extract.py` | Reads pages, products, budget and features, including what the client does not want |
| `copilot/classifier.py` | Trained models and the decision to ask a person |
| `copilot/pricing.py` | All price rules |
| `copilot/audit/` | Page measurement, checks and agents |
| `copilot/llm.py` | The only place that calls Claude |
| `evals/` | Model choice, final tests and saved results |
| `views/` | App screens |

## Tests and training

```bash
pip install -r requirements-dev.txt
pytest                              # automated tests
python -m evals.select_model        # compare models and retrain
python -m evals.final_test          # score the final test set
python -m evals.final_test --claude # also score Claude (about 98 paid calls)
```

`select_model` replaces the frozen model. To reproduce the published scores, run `final_test` first.

## Settings

| Variable | Purpose | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Turns on Claude | Off |
| `COPILOT_MODEL` | Claude model | `claude-opus-5-6` |
| `COPILOT_DAILY_CALLS` | Daily limit on AI calls | 300 |
| `COPILOT_SAVE_FEEDBACK` | Set to `1` to store team decisions | Off |

## Credits

Prices and case studies: cynbit.in, captured on 27 December 2026. Built with help from Claude Code, an AI coding assistant.
