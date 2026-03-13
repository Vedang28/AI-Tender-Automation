# Template Map — ADQ Tender Review Documents

> This file documents every `{{placeholder}}` in both Word templates and maps each to its corresponding `extracted_fields.field_key` in the database.
>
> **When ADQ provides their real Word templates**, update this file with any new placeholders or changed field names. The export engine code itself does not need to change — only this mapping.

---

## Shared Placeholders (Both Templates)

| Placeholder | Source | Description |
|---|---|---|
| `{{nit_number}}` | `extracted_fields.nit_number` | Tender / NIT Number |
| `{{issuing_authority}}` | `extracted_fields.issuing_authority` | Issuing Authority / Client |
| `{{date_generated}}` | System (runtime) | Date the document was generated (DD MMMM YYYY) |
| `{{reviewer_name}}` | `users.name` (reviewer) | Name of the reviewer who verified the fields |
| `{{manager_name}}` | `users.name` (manager) | Name of the manager who approved the tender |
| `{{version_number}}` | `exports.version` | Auto-incremented version number (1, 2, 3…) |

---

## Technical Review Template — `templates/technical_review.docx`

### Cover Page

| Placeholder | Maps to `field_key` | Section |
|---|---|---|
| `{{nit_number}}` | `nit_number` | Cover page metadata table |
| `{{issuing_authority}}` | `issuing_authority` | Cover page metadata table |
| `{{date_generated}}` | *(runtime)* | Cover page metadata table |
| `{{reviewer_name}}` | *(user)* | Cover page metadata table |
| `{{manager_name}}` | *(user)* | Cover page metadata table |
| `{{version_number}}` | *(exports.version)* | Cover page metadata table |

### Header / Footer

| Placeholder | Location |
|---|---|
| `{{nit_number}}` | Header (right-aligned) |
| `{{date_generated}}` | Footer (centred) |
| `{{version_number}}` | Footer (centred) |

### Section 1 — Tender Overview

| Placeholder | Maps to `field_key` |
|---|---|
| `{{nit_number}}` | `nit_number` |
| `{{issuing_authority}}` | `issuing_authority` |
| `{{work_description}}` | `work_description` |
| `{{location_of_work}}` | `location_of_work` |
| `{{estimated_cost}}` | `estimated_cost` |
| `{{completion_period}}` | `completion_period` |

### Section 2 — Scope of Work

| Placeholder | Maps to `field_key` |
|---|---|
| `{{scope_of_work}}` | `scope_of_work` |
| `{{work_description}}` | `work_description` |

### Section 3 — Technical Eligibility Criteria

| Placeholder | Maps to `field_key` |
|---|---|
| `{{technical_eligibility}}` | `technical_eligibility` |
| `{{experience_required}}` | `experience_required` |
| `{{turnover_requirement}}` | `turnover_requirement` |

### Section 4 — Project Timeline & Duration

| Placeholder | Maps to `field_key` |
|---|---|
| `{{completion_period}}` | `completion_period` |
| `{{defect_liability_period}}` | `defect_liability_period` |
| `{{key_dates}}` | `key_dates` |

### Section 5 — Special Conditions & Deviations

| Placeholder | Maps to `field_key` |
|---|---|
| `{{special_conditions}}` | `special_conditions` |

### Section 7 — Sign-Off

| Placeholder | Source |
|---|---|
| `{{reviewer_name}}` | `users.name` |
| `{{manager_name}}` | `users.name` |
| `{{date_generated}}` | System (runtime) |

---

## Commercial Review Template — `templates/commercial_review.docx`

### Cover Page

*(Same as Technical Review — see Shared Placeholders above)*

### Header / Footer

*(Same as Technical Review)*

### Section 1 — Tender Overview

| Placeholder | Maps to `field_key` |
|---|---|
| `{{nit_number}}` | `nit_number` |
| `{{issuing_authority}}` | `issuing_authority` |
| `{{estimated_cost}}` | `estimated_cost` |
| `{{tender_fee}}` | `tender_fee` |
| `{{bid_validity}}` | `bid_validity` |

### Section 2 — Financial Requirements

| Placeholder | Maps to `field_key` |
|---|---|
| `{{estimated_cost}}` | `estimated_cost` |
| `{{emd_amount}}` | `emd_amount` |
| `{{performance_security}}` | `performance_security` |
| `{{mobilisation_advance}}` | `mobilisation_advance` |
| `{{retention_money}}` | `retention_money` |
| `{{tender_fee}}` | `tender_fee` |

### Section 3 — Payment Terms & Conditions

| Placeholder | Maps to `field_key` |
|---|---|
| `{{payment_terms}}` | `payment_terms` |
| `{{price_escalation}}` | `price_escalation` |

### Section 4 — Tax & Statutory Compliance

| Placeholder | Maps to `field_key` |
|---|---|
| `{{gst_applicability}}` | `gst_applicability` |
| `{{income_tax_tds}}` | `income_tax_tds` |

### Section 5 — Risk Clauses & Legal Terms

| Placeholder | Maps to `field_key` |
|---|---|
| `{{liquidated_damages}}` | `liquidated_damages` |
| `{{arbitration_clause}}` | `arbitration_clause` |
| `{{defect_liability_period}}` | `defect_liability_period` |

### Section 6 — Key Submission Dates

| Placeholder | Maps to `field_key` |
|---|---|
| `{{bid_validity}}` | `bid_validity` |
| `{{key_dates}}` | `key_dates` |

### Section 8 — Sign-Off

*(Same as Technical Review — see Shared Placeholders above)*

---

## Complete Field Coverage (All 25 Fields)

| # | Field Key | Technical Review | Commercial Review |
|---|---|:---:|:---:|
| 1 | `nit_number` | ✅ | ✅ |
| 2 | `issuing_authority` | ✅ | ✅ |
| 3 | `work_description` | ✅ | — |
| 4 | `location_of_work` | ✅ | — |
| 5 | `estimated_cost` | ✅ | ✅ |
| 6 | `emd_amount` | — | ✅ |
| 7 | `performance_security` | — | ✅ |
| 8 | `defect_liability_period` | ✅ | ✅ |
| 9 | `completion_period` | ✅ | — |
| 10 | `scope_of_work` | ✅ | — |
| 11 | `technical_eligibility` | ✅ | — |
| 12 | `experience_required` | ✅ | — |
| 13 | `turnover_requirement` | ✅ | — |
| 14 | `bid_validity` | — | ✅ |
| 15 | `mobilisation_advance` | — | ✅ |
| 16 | `retention_money` | — | ✅ |
| 17 | `price_escalation` | — | ✅ |
| 18 | `liquidated_damages` | — | ✅ |
| 19 | `arbitration_clause` | — | ✅ |
| 20 | `payment_terms` | — | ✅ |
| 21 | `gst_applicability` | — | ✅ |
| 22 | `income_tax_tds` | — | ✅ |
| 23 | `key_dates` | ✅ | ✅ |
| 24 | `tender_fee` | — | ✅ |
| 25 | `special_conditions` | ✅ | — |
