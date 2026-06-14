# Commandes Sprint 86X.1.1 — Deribit Settlements Cleanup

## Audit roadmap cleanup

```powershell
python run.py roadmap-cleanup-audit `
  --active-roadmap-path config\roadmap\active_roadmap.yml `
  --backlog-archive-path config\roadmap\backlog_archive.yml `
  --archived-item "Deribit Settlements" `
  --output-json reports\roadmap_archive\deribit_settlements_cleanup_audit.json `
  --fail-on-warning
```

## Test dédié

```powershell
python -m pytest tests\test_sprint86x11_deribit_settlements_cleanup.py -q
```

## Résultat attendu

```text
2 passed
```

L'audit doit retourner :

```json
{
  "status": "ok",
  "decision": "archived_not_active",
  "active_reference_count": 0
}
```
