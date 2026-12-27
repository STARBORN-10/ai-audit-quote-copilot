# AI Audit & Quote Copilot

Shows a client their new website, what is wrong with the old one, and what it costs at Cynbit's published prices. A person approves every proposal. It understands English, Hindi and Hinglish.

Made by Soham Wadekar for Cynbit's AI/ML Engineer Intern task. This is a concept, not an official Cynbit product.

**[Open the live app](https://ai-audit-quote-copilot-soham-wadekar.streamlit.app/)** · [Watch the video (2:42)](https://drive.google.com/file/d/1yniA30Sp71Ec_kkqYxgPNpQSttJv3jPS/view?usp=sharing) · [Project report](docs/project-report.pdf) · [Opportunity report](docs/opportunity-report.pdf) · [Technical report](docs/technical-report.pdf)

![Start screen with two choices: build a new website, or upgrade the current one](docs/images/start.png)

**Build a new website.** Answer a few easy questions and watch a homepage take shape, with a live price. Add a link to a website you like and the design borrows its colours and lettering style.

![Form on the left, live homepage design and price on the right](docs/images/new-website.png)

**Type it or say it.** Describe the website in Hindi, English or Hinglish. The app ticks the matching options and updates the design and price, and Undo takes it back. Speaking uses the browser's own speech recognition, so it needs Chrome, Edge or Safari.

**Upgrade a website.** Paste a link. Five agents find what to fix, then you see a new design beside the old page, and the cost of improving it or starting fresh.

![Numbered problems marked on a screenshot of the website](docs/images/website-check.png)

![The old page next to the new design](docs/images/before-after.png)

**Ask about the price.** Each request it finds is marked as in the price, to be agreed, or not in the price, with what cynbit.in says about it. The Questions tab answers in the same way, and says so when it does not know.

![A particle morph request marked "agree the detail first", with quotes from cynbit.in](docs/images/requests.png)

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

1. Choose **Start my new website**, then **Fill in an example for me**. Tap a few options and watch the design and price change.
2. Go back and choose **Old shop website**. It finds the faults planted in a fictional shop and shows a new design next to it.
3. Choose **Saree shop in Hinglish**. The total is from ₹27,998, and the payment gateway is not charged twice.
4. In **Upgrade my website**, paste a link and ask for a 3D animation in your own words. The price, the advice and the moving design all follow.
5. Ask for something unusual, such as "a particle morph in the hero" or "AR try-on". Read **Price**, then ask your own question under **Questions**.
6. In **Start my new website**, type or say "Meri saree ki dukaan hai, online store chahiye, budget tees hazaar".
7. Open **Behind the scenes**, then **Test results**, to see where the system goes wrong.

## How it works

```mermaid
flowchart LR
  A[Answers, message or PDF] --> B[Read details]
  B --> D[Trained model + rules]
  W[Website] --> C[Measure in Chrome]
  C --> S[5 specialist agents] --> L[Lead agent]
  D --> P[Fixed price list]
  B --> K[Homepage design]
  I[Website they like] --> K
  K --> T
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
| `copilot/scope.py` | Compares each request with the price and with facts from cynbit.in |
| `copilot/ask.py` | Answers questions about a finished quote |
| `copilot/concept.py` | Draws the homepage design from the answers and any borrowed colours |
| `copilot/brief.py` | Turns the simple questions into a request the system can read |
| `copilot/audit/` | Page measurement, checks and agents |
| `copilot/llm.py` | The only place that calls Claude |
| `evals/` | Model choice, final tests and saved results |
| `views/`, `ui/` | App screens, and their styles and custom parts |

## Tests and training

```bash
pip install -r requirements-dev.txt
pytest                              # automated tests
python scripts/check_facts.py       # check every saved cynbit.in quote on the live site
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

Prices and case studies: cynbit.in, captured on 27 December 2026. Built with help from Claude Code, an AI coding assistant. The start page animation is original code, guided by the MotionSites web design skill.
