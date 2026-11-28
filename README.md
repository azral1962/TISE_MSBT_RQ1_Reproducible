# TISE–MSBT RQ1: Executable Reference Model and Proof Datasets

**Scope:** RQ1 (coherence, temporal representation, bounded executability). This is **not** an operational/empirical digital twin, an LLM recommender, nor the exact source archive of `paper-02.pdf`.

## Run (Python 3.10+, standard library only)

```bash
python run.py --out outputs --seeds 30 --seed 42
python -m unittest discover -s tests -v
```

The first command builds **all machine-generable RQ1 data**. Optional `matplotlib` automatically creates four PNG charts; otherwise all CSV/JSON datasets and tests still run. Use `--no-plots` to skip charts.

## What is generated?

| Folder | Contents and role |
|---|---|
| `A1_mission_requirements/` | Stakeholders, 18 requirements, five-layer links, mission boundaries |
| `A2_entities/` | Six synthetic PSKVE Food Passports, operations, authorizations and full model |
| `A3_vomr_pskve/` | Typed exchange network and VOMR contracts (schematic) |
| `A4_temporal_mig/` | Planned, committed and realized temporal profiles (synthetic) |
| `A5_architecture/` | Five-layer executable-reference architecture and traceability |
| `A6_experiment_protocol/` | E1–E4 testing protocol |
| `A7_evidence/` | Evidence summary, explicit unsupported claims |
| `E1_coherence/` | Competency questions and 10 negative semantic probes |
| `E2_representation/` | B0–B3 **feature support**, not independent formalism ranking |
| `E3_temporal/` | Hourly events, MIGs, mass/cash balances, 14 scenarios, 30 seeds, summary stats |
| `E4_executable_and_expert/` | Exhaustive 320-case toy oracle + intentionally **blank** review/field-data templates |
| `figures/` | Optional plots from computed results |
| `run_manifest.json` | Seed, Python/platform, SHA-256 for all dataset files |

## Reproducibility and interpretation

The six-product source benchmark described in `paper-02.pdf` specifies synthetic raw input 500 kg, output yield 0.8 and residue 0.2, and product targets of `(120,80,60,60,40,40)` kg. This package uses those values as **illustrative synthetic starting settings**, but its scheduling, demand curves, shelf-life and cash assumptions are independent simplified reference choices. **Do not claim reproduction of the manuscript's original numerical trajectories.**

The `E2` comparator intentionally measures nested representation feature support B0–B3. It does **not** establish greater expressiveness or human modeling efficiency against feature-matched competing formalisms.

The 320-state-control-pair exhaustive check follows the restricted abstract model described in the source manuscript. It proves agreement with a separately coded oracle **only for the toy state space**, not the full hybrid system.

The digital Food Passports do **not** prove nutrition, taste, affordability, legal ownership, actual ecosystem value, or environmental impact. All prices, agent capacities, interest, fees, consumption curves, scenarios and balances are synthetic placeholders.

`E4_executable_and_expert/expert_review_BLANK.csv` and `campus_data_collection_BLANK.csv` are **empty on purpose**. No human expert opinion or observed campus data is fabricated. RQ1 cannot be declared fully validated without these additional studies.

## Paper-02 integration boundaries

Supplied manuscript: *Mission Workflow and Intensity Graphs: A Unified Framework for Modeling Mission-Oriented Ecosystems* (10 pages). Its reported tests are independent **author-reported evidence**. This implementation is an additional reproducible teaching/research demonstrator and should be cited as such, not presented as the manuscript's original execution package.

## Files

- `model.py`: reference schema, six passports, 18 requirements, E1 and E2.
- `simulator.py`: conservative temporal reference slice, E3 and finite-state E4.
- `run.py`: CSV/JSON writers, statistics, optional figures, evidence and manifest.
- `tests/test_rq1.py`: executable checks and guards.

## Extend with real data

Collect observed demand, supply delays, menu specifications, food safety evidence, and waste measurements with appropriate authorization. Specify ground truth and validation windows, then replace synthetic assumptions in `model.py` and `simulator.py`; keep synthetic and empirical experiments in distinct folders and manifests. Conduct independent expert reviews and report disagreement and corrections.

## Optional Streamlit data explorer

```bash
pip install -r requirements-dashboard.txt
streamlit run dashboard.py
```

This interface reads the generated CSV/JSON tables and allows interactive inspection. It is **not** needed for the standard-library data-generation pipeline.

## Reported source results (not generated)

`outputs/source_reference/paper02_REPORTED_NOT_GENERATED.csv` and
`paper02_REPORTED_VERIFICATION_NOT_GENERATED.csv` record selected published
benchmarks from the uploaded `paper-02.pdf`, clearly separated from outputs
computed by this code. They are useful for provenance and future replication,
but **must not** be presented as independent reproductions of that study.

Synthetic scenario results may be counterintuitive: a late shipment or restricted
production can sometimes reduce meal expiry by changing when meals become ready.
This illustrates a simplified perishability/scheduling interaction, **not** evidence
that a supply disruption improves real-world campus food service.
