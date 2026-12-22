# Tornare dalla 3.0.0 alla 2.17.4

La 2.17.4 resta scaricabile: tag [`v2.17.4`](https://github.com/LexCraft-IT/mcp-legal-it/releases/tag/v2.17.4),
ramo `support/2.x`. Attenzione: ha i tre errori elencati nella nota della 3.0.0 (art. 7 c.p.c., servitù,
clausola della procura) e non conosce il saggio legale del 2027.

## Un singolo utente

- **Claude Desktop**: scarica `legal-it-2.17.4.mcpb` dalla release e installalo sopra la 3.0.0.
- **Plugin di Claude Code**, da un terminale; poi chiudi e riapri Claude Code:

  ```bash
  claude plugin marketplace remove mcp-legal-it
  claude plugin marketplace add https://github.com/LexCraft-IT/mcp-legal-it.git#v2.17.4
  claude plugin install legal-it@mcp-legal-it
  ```

  Il marketplace resta fermo alla 2.17.4 finché non lo si toglie e si riaggiunge senza `#v2.17.4`.

I documenti generati, i dati dello studio (`~/.claude/legal-it/studio.json`) e le impostazioni non vengono toccati.

## Tutti gli utenti (maintainer)

Il plugin segue `main` e si aggiorna quando il numero di versione cambia: si pubblica il contenuto della
2.17.4 con un numero più alto. Non si sposta un tag e non si forza `main`.

```bash
git fetch origin --tags && git switch -c hotfix/3.0.1-rollback origin/main
git rm -rq . && git checkout v2.17.4 -- .
# 3.0.1 in: pyproject.toml, plugin/server/pyproject.toml, dxt/manifest.json, plugin/server/manifest.json,
# plugin/.claude-plugin/plugin.json, .claude-plugin/marketplace.json, plugin/server/uv.lock (only our package);
# a line in CHANGELOG.md and plugin/CHANGELOG.md
python3 -c "import sys; sys.argv=['release.py']; import release; release.verify_all_versions('3.0.1')"
```

PR su `main`, CI verde, ok del proprietario, fusione con `--admin`, poi `git tag -a v3.0.1` e
`git push origin refs/tags/v3.0.1` (solo quel tag). `release.yml` prepara i pacchetti. Va detto nella nota che
la 3.0.1 è la 2.17.4 ripubblicata.
