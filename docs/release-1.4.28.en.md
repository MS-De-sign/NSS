# NSS 1.4.28 · UTF-8 in the Windows terminal

[Deutsch](release-1.4.28.md) · [Documentation](README.md)

NSS already stores node names as UTF-8. A Windows console with older OEM code page could still misrepresent these correct bytes. For example, `Wärmekapazität` became `W├ñrmekapazit├ñt`. The database was not damaged. Only the terminal display was wrong.

## Automatic correction

The Windows launcher configures the PowerShell and console encoding before every Core call:

```powershell
.\scripts\nss.ps1 recall 24 --depth 3 --min-score 0.2
```

A previous version of `chcp 65001` is no longer necessary. The direct call of `nss.exe` also sets its Windows console code page to UTF-8.

Example output

```text
1224  concept  höchste Dichte                    ->ERREICHT  score=0.278719  depth=1
1235  concept  hohe spezifische Wärmekapazität  ->BESITZT   score=0.278719  depth=1
1260  concept  Kühlmedium                        ->DIENT_ALS score=0.278719  depth=1
```

## Automatic test

The Windows end-to-end test creates a node `Wärmekapazität` in a separate temporary database. This is then searched for over `scripts/nss.ps1` and the returned bytes are strictly read as UTF-8. This checks both the core and the actual user mooder.

## Compatibility

- Program version: `1.4.28`
- Database schema: still `1`
- no migration required
- Unchanged learning, review, MCP and response protocols
- no change in association scores or stored access data
