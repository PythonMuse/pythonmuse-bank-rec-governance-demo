# Contributing to PythonMuse Bank Rec Governance Demo

Thanks for stopping by! This repo is part of the **PythonMuse** project — a growing collection of open-source patterns showing how accounting, audit, and finance teams can use AI responsibly, with metadata, SKILLs, and governance baked in.

We'd love your help making it better.

---

## Ways to contribute (in increasing time investment)

### 🌱 5 minutes — react and share
- ⭐ **Star the repo** so others find it
- 💬 **Open a [Discussion](../../discussions)** if you have a use case, a war story, or a "could you also show…" idea
- 🐦 **Share it** with someone who closes the books every month

### 🧠 30 minutes — give feedback
- 🐛 **[Open an issue](../../issues)** if something is broken, unclear, or wrong (accounting-wise *or* technically — we welcome both)
- 📖 **Suggest a SKILL we're missing** — e.g. accruals review, intercompany matching, lease schedule, revenue recognition cutoff
- 🏛️ **Suggest a regulation to add** to `regulation_sources.yaml` (US GAAP, IFRS, state-level, non-US tax authorities)

### 🛠️ A few hours — contribute code or content
- ✍️ **Improve a SKILL** — better cleaning logic, more match tiers, more validation checks
- 🆕 **Add a new SKILL** following the existing pattern (`skills/<name>/SKILL.md` + `scripts/<name>.py` + tests)
- 🌍 **Add a new metadata example** for a different industry or jurisdiction
- 🧪 **Write tests** for the gaps — anything in `skills/regulation-aware-tax-analysis/` is a great starting point
- 📝 **Improve the docs** — README, DEMO_SCRIPT, metadata/README — clarity wins

### 🚀 Significant — adapt it to a new domain
- 💡 **Fork it** for a different close process (AR aging, AP aging, fixed assets, deferred revenue) and link back so we can showcase variants
- 🏢 **Stand up a private internal version** at your company and let us know what worked / what you had to change

---

## How to submit a change

1. **Fork** the repo
2. **Create a branch:** `git checkout -b your-feature-name`
3. **Make the change**, keeping the project conventions:
   - New SKILLs follow `skills/<kebab-case-name>/SKILL.md` + `scripts/<snake_case>.py`
   - New metadata files go in `metadata/` with a short header comment
   - New regulations get an entry in `regulation_sources.yaml` AND a cached file in `guidance_cache/` AND a mapping rule in `data/reference/cash_tax_mapping_model.yaml`
   - New controls get a `CP-NN` entry in `control_points.yaml` AND a `VAL-NN` check in `skills/ai-output-validation/scripts/validate_outputs.py`
4. **Run the test suite:** `pytest tests/ -q` — all tests should pass
5. **Run the end-to-end workflow:** `python scripts/run_demo_workflow.py --force` — should end with 12/12 validation
6. **Update relevant docs** — README, metadata/README, or the SKILL.md you touched
7. **Submit a pull request** with a short description of *what* and *why*

---

## Style guidelines

- **Python:** standard library + pandas/openpyxl/pdfplumber/PyYAML; keep dependencies minimal
- **YAML:** 2-space indent; lowercase keys with underscores; include a short comment header explaining the file's purpose
- **Markdown:** clear headings; use tables for control mappings; link to other files rather than duplicating content
- **Commits:** descriptive subject (one line, ≤72 chars); body explaining *why* if non-obvious
- **No secrets, no real client data, no real PII** — ever

---

## What we won't merge

- Code that bypasses validation (`fails closed` is a core principle)
- Hardcoded balances, periods, or filenames where metadata could be used
- AI-generated docstrings or comments on code the PR doesn't touch
- "Improvements" with no clear use case (over-engineering)
- Changes to `data/raw/` (raw source files are immutable by design)

---

## Community values

- **Real accounting > shiny AI.** Every change should make the workflow more useful for a controller, an auditor, or a tax preparer — not just more impressive in a demo.
- **Governance over magic.** If an AI step can't be explained, controlled, and audited, it doesn't belong here.
- **Documentation is part of the contribution.** Code without docs is half a feature.
- **Be kind.** We're trying to bridge two communities (accounting + engineering) that don't always speak the same language. Patience with both sides goes a long way.

---

## License

By contributing, you agree that your contributions will be licensed under the same license as the project ([LICENSE](LICENSE)).

---

## Questions?

- 💬 **General questions / ideas:** open a [Discussion](../../discussions)
- 🐛 **Bug reports / specific changes:** open an [Issue](../../issues)
- 📧 **Private inquiries:** reach out via the contact info in the [PythonMuse profile](../../../)

**Thank you for helping build governed, trustworthy AI workflows for accounting.** Every contribution — even a typo fix — makes this pattern easier for the next person who lands here.
