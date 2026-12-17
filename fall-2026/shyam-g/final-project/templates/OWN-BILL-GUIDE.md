# Auditing your own bill

This guide is for checking **your own** medical bill against **your own** insurer's Explanation of Benefits (EOB), on your own computer. The project never receives your files.

## 1. Make your private folder
Copy the template into `my-bills/`. Git ignores this folder, so your bill is never committed.
```powershell
New-Item -ItemType Directory -Force my-bills
Copy-Item templates/own-bill.csv my-bills/my-visit.csv
```

## 2. Fill it in from your paper documents
Open `my-bills/my-visit.csv` in Excel or any text editor. Delete the `EXAMPLE` row. Add one row per line:

| Column | Bill rows (`source` = `bill`) | EOB rows (`source` = `eob`) |
|---|---|---|
| `source` | `bill` | `eob` |
| `line_ref` | Anything that helps you find the line again, e.g. `B1` | e.g. `E1` |
| `date` | Date of service, `YYYY-MM-DD` | Date of service |
| `code` | The service or procedure code printed on the line | The code on the EOB line |
| `description` | Short description | Short description |
| `units` | Units or quantity (1 if not shown) | Units |
| `amount_charged` | The charge for the line | "Billed" or "Amount charged" |
| `allowed` | leave blank | "Allowed" or "Approved amount" |
| `plan_paid` | leave blank | "Plan paid" or "Insurance paid" |
| `you_owe` | What the bill asks **you** to pay for this line | "Your responsibility" or "You may owe" |
| `network` | leave blank | `in-network` or `out-of-network` |
| `place_of_service` | e.g. `emergency department`, `office`, `outpatient` | leave blank |
| `note` | optional | optional |

Add one more row with `source` = `bill_total` and the bill's **total amount due** in `you_owe`.

**Do not type** your name, address, date of birth, member ID, or account numbers. The template has no columns for them, and the tool doesn't need them.

To see what a filled-in file looks like, open [`data/samples/sample-own-bill.csv`](../data/samples/sample-own-bill.csv). Everything in it is synthetic.

## 3. Run it
Set up once (see the README), then:

- `billright mine my-bills/my-visit.csv`: runs offline. No AI, no network.
- `billright mine my-bills/my-visit.csv --live`: before anything is sent, shows you the exact text that would go to the AI and asks for your approval. If you say no, you still get the offline report.

## What the results mean
Every flag is a **possible issue worth asking about**, not a finding that you were overcharged. Each flag shows the two lines it compared and the arithmetic, so you can check it yourself. The provider's billing office and your insurer are the authority on your bill. This tool is not medical or legal advice.
