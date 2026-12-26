# Skills cotidianas (everyday skills)

**8 skills for Claude Code and Codex.** They tidy your downloads, prove a backup can be restored, spot personal data before you share a file, and show where a tutorial loses people.

[Português](README.md)

```bash
npx skills add okauaalves/skills-cotidianas
```

![Terminal demo: privacy-scan finds an email and a Brazilian CPF without printing them](docs/demo.gif)

The skills and reports are written in Portuguese. You can ask in English, and your assistant can translate the results.

| Ask | Skill |
|---|---|
| "Sort my downloads by project." | [`organize-downloads`](skills/organize-downloads/SKILL.md) |
| "Could I actually recover this folder?" | [`backup-automation`](skills/backup-automation/SKILL.md) |
| "Get this project ready for whoever takes over tomorrow." | [`project-handoff`](skills/project-handoff/SKILL.md) |
| "Could someone else run this?" | [`repository-health`](skills/repository-health/SKILL.md) |
| "Is this file safe to send?" | [`privacy-scan`](skills/privacy-scan/SKILL.md) (Brazilian ID and phone formats) |
| "What changed on this page?" | [`browser-research`](skills/browser-research/SKILL.md) |
| "Do these screenshots identify someone when read together?" | [`revisar-sequencia`](skills/revisar-sequencia/SKILL.md) |
| "Which step did people get stuck on?" | [`revisar-passo`](skills/revisar-passo/SKILL.md) |

## Good to know

- Nothing moves until you approve the plan, and moves can be undone.
- No skill deletes your files or backups.
- Only `browser-research` uses the network, on domains you allow, plus `backup-automation` if your backup destination is remote.
- The scripts run on your computer. Your AI assistant may still read their output and any file you ask it to open.

Needs Python 3.10 or newer, with no extra packages. `backup-automation` also needs [restic](https://restic.net). Run the tests with `python testar.py`.

Made by [Kauã Vieira Alves](https://github.com/okauaalves). [MIT](LICENSE) license.
