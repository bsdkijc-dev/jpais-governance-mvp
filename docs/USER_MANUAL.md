# JPAIS Governance MVP — User Manual

## Signing In
1. Launch the application at `http://127.0.0.1:8501`.
2. Enter your assigned username and password.
3. Select **EN** or **ID** in the sidebar to switch interface labels.

## Modules
1. **Executive Dashboard**: View KPIs with strict separation between Requested, Recommended, Approved, Committed, and Actual figures.
2. **Organisation**: Inspect divisions (`D01`–`D10`). Approved divisions can only be modified by `EXECUTIVE_LEADERSHIP`.
3. **Business Processes**: Search and filter institutional workflows by domain and inspect inputs/outputs.
4. **Delegation of Authority**: View authority records, effective/expiry dates, and unset threshold placeholders.
5. **RACI Matrix**: Assign `R`, `A`, `C`, `I` roles per process and verify that each operational process has exactly one `A` and at least one `R`.
6. **Programmes & Activities**: Register programmes, activities, outputs, and performance indicators.
7. **Budget Requests**: Create requests and add itemised lines. `total_cost = quantity * unit_cost` and request totals are automatically recalculated.
8. **Financial Verification**: Run automated checks (arithmetic, missing justifications, duplicate warnings, funding status) and record human reviews.
9. **Executive Approval**: Authorised human executives (`EXECUTIVE_LEADERSHIP`) record formal decisions (`APPROVED`, `APPROVED WITH CONDITIONS`, `APPROVED REDUCED SCOPE`, `DEFERRED`, `RETURNED FOR REVISION`, `NOT APPROVED`) and clear requests for expenditure.
10. **Expenditure Monitoring**: Record disbursements with supporting evidence references, monitor budget variance, and perform independent verification.
11. **Risk & Internal Control**: Register risks (auto-classified `LOW` to `CRITICAL`) and link internal controls.
12. **Reports**: Preview and export authorised governance tables in `CSV`, `XLSX`, `JSON`, or `PDF`.
13. **Administration**: View audit logs, run manual backups, test restores, and manage users.
