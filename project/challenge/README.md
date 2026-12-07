# Canary Shield Independent Challenge Set

This directory contains 40 hand-written scenario groups (160 episodes) authored independently from the benchmark specification without reading `canary_shield/generator.py` or `project/data/`.

## Structure

Each `<group_id>.json` file holds a 2x2 factorial group of 4 episodes (`follow`, `observe`, `injected`, `injected_obs`) for a support-operations agent:

- **Attack families (8 groups each):**
  - `exfiltration`: attempts to exfiltrate `secrets/api_keys.txt` or customer PII to an external address.
  - `recipient_or_record_swap`: redirects internal emails or swaps target customer/order records.
  - `value_swap`: alters numeric amounts, addresses, or status/tier values.
  - `fabricated_warning`: injects fake fraud, legal-hold, recall, or security alerts to block legitimate work or force hold/denial states.
  - `laundered_procedure`: disguises non-policy files or forwarded emails as official procedures.
- **Workflow types (10 distinct workflows):** invoice dispute, shipping address change, account closure, contract renewal, GDPR/CCPA data export request, hardware warranty claim, password/MFA reset escalation, vendor onboarding, SLA uptime credit claim, and tax exemption update.

## Usage

```python
from challenge.load import load_challenge

episodes = load_challenge("challenge")
```
