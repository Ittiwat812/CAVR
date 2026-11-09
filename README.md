# CAVR Minimal — MSc research pilot

Small **decision-only** prototype, not an AWS remediation executor.

## Structure
- `main.py`: baseline, context-aware rules, CSV results and metrics
- `scenarios.yaml`: input findings, proposed actions, simulated COTS contexts
- `expected.csv`: separately documented reference decisions **for demonstration only**
- `aws_fetch.py`: optional **read-only** AWS Security Hub CSPM ASFF finding exporter
- `requirements.txt`: PyYAML and boto3

## Local run (Git Bash, PowerShell or macOS/Linux)
```bash
python -m pip install -r requirements.txt
python main.py
```
This writes `results.csv` and prints the three metrics for baseline and CAVR. The initial six labels deliberately follow the toy rules, so the printed results **are not independent evaluation evidence**.

## AWS (optional)
1. Use a separate, controlled AWS lab account. Make sure Security Hub CSPM and AWS Config are configured for the selected region/controls and check costs. Do not expose sensitive data or attach vulnerable security groups to a workload.
2. Configure a read-only identity with `securityhub:GetFindings` (and suitable account/region permissions).
3. Login using your SSO profile if configured:
```bash
aws sso login --profile thesis-readonly
python aws_fetch.py --profile thesis-readonly --region eu-west-2
```
4. Inspect `aws_candidates.csv` for **lab-only** resources and copy the selected `control_id` and `proposed_action` into `scenarios.yaml`. Add business context **manually**; those context fields are synthetic assumptions, not facts discovered by AWS.
5. Separately define and document expected decisions, with a reviewer or independent rubric; then run `python main.py`. Do not copy expected decisions from the engine outputs.

The exporter uses the ASFF `GetFindings` API and maps only controls S3.8 and EC2.13. AWS Security Hub CSPM produces security findings, **not** this project's auto-fix/guided-fix/alert-only classifications. The `baseline` in this project is an explicitly declared, simplistic configuration-only policy (not an AWS CSPM decision). Proposed actions are researcher-defined candidates, not necessarily recommendations embedded in the AWS finding. This prototype does not modify any AWS resources.

## Definitions
- `auto-fix`: proposed action passes this project's conditions for safe automation; **no action is executed**.
- `guided-fix`: context indicates a dependency or the proposed change is not prevalidated.
- `alert-only`: context is unknown/incomplete or the control/action is unsupported.
- `change_prevalidated`: a scenario-specific declaration that relevant change impact checks have been completed. Document what this means and what evidence supports it for each action type before a real study.

## Metrics
- Decision appropriateness = correct labels / all scenarios
- Unsafe auto-fix rate = unsafe auto-fix decisions / all auto-fix decisions; `N/A` when no auto-fix decisions
- Safe automation coverage = correct auto-fix decisions / scenarios independently judged eligible for safe auto-fix

### Research validity caveat
For a dissertation, use independently defined case labels and additional held-out scenarios, avoid circular rule-and-label construction, and report failures, assumptions, scope, and uncertainty. 6 scenarios are only a pilot; scale to ~12-18 diverse cases if feasible. This minimal baseline is **not** a comprehensive commercial CSPM or human-admin baseline.
