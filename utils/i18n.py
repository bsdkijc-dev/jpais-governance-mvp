"""Bilingual English / Indonesian UI label helper."""

LABELS = {
    "EN": {
        "nav_overview": "1. Executive Dashboard",
        "nav_org": "2. Organisation",
        "nav_proc": "3. Business Processes",
        "nav_auth": "4. Delegation of Authority",
        "nav_raci": "5. RACI Matrix",
        "nav_prog": "6. Programmes & Activities",
        "nav_budget": "7. Budget Requests",
        "nav_verify": "8. Financial Verification",
        "nav_approve": "9. Executive Approval",
        "nav_monitor": "10. Expenditure Monitoring",
        "nav_risk": "11. Risk & Internal Control",
        "nav_reports": "12. Reports",
        "nav_admin": "13. Administration",
        "logout": "Sign Out",
        "language": "Language",
    },
    "ID": {
        "nav_overview": "1. Dasbor Eksekutif",
        "nav_org": "2. Organisasi & Divisi",
        "nav_proc": "3. Katalog Proses Bisnis",
        "nav_auth": "4. Delegasi Kewenangan",
        "nav_raci": "5. Matriks RACI",
        "nav_prog": "6. Program & Kegiatan",
        "nav_budget": "7. Permintaan Anggaran",
        "nav_verify": "8. Verifikasi Keuangan",
        "nav_approve": "9. Persetujuan Eksekutif",
        "nav_monitor": "10. Pemantauan Belanja",
        "nav_risk": "11. Risiko & Pengendalian Internal",
        "nav_reports": "12. Laporan & Ekspor",
        "nav_admin": "13. Administrasi Sistem",
        "logout": "Keluar",
        "language": "Bahasa",
    },
}


def t(key: str, lang: str = "EN") -> str:
    return LABELS.get(lang, LABELS["EN"]).get(key, key)
