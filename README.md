# Skills cotidianas

**8 skills em português para o Claude Code e o Codex.** Elas organizam downloads, provam que o backup volta, acham dados pessoais antes do envio e explicam onde um tutorial trava.

[English](README.en.md)

```bash
npx skills add okauaalves/skills-cotidianas
```

![Demonstração no terminal: privacy-scan encontra um e-mail e um CPF sem mostrar os dados](docs/demo.gif)

## Peça assim

| Você diz | Skill |
|---|---|
| "Separe meus downloads por projeto." | [`organize-downloads`](skills/organize-downloads/SKILL.md) |
| "Consigo recuperar esta pasta?" | [`backup-automation`](skills/backup-automation/SKILL.md) |
| "Prepare o projeto para quem assume amanhã." | [`project-handoff`](skills/project-handoff/SKILL.md) |
| "Outra pessoa conseguiria rodar isto?" | [`repository-health`](skills/repository-health/SKILL.md) |
| "Posso enviar este arquivo?" | [`privacy-scan`](skills/privacy-scan/SKILL.md) |
| "O que mudou neste edital?" | [`browser-research`](skills/browser-research/SKILL.md) |
| "Dá para saber quem é juntando estes prints?" | [`revisar-sequencia`](skills/revisar-sequencia/SKILL.md) |
| "Em que passo as pessoas travaram?" | [`revisar-passo`](skills/revisar-passo/SKILL.md) |

## Teste sem instalar

```bash
git clone https://github.com/okauaalves/skills-cotidianas
cd skills-cotidianas/skills/privacy-scan
python scripts/revisar.py exemplos/conversa-ficticia.txt
```

O exemplo tem um e-mail e um CPF inventados. O relatório mostra a linha e a categoria, nunca o dado.

## O que elas não fazem sem você

- **Mover arquivos:** você vê o plano, aprova cada grupo e pode desfazer.
- **Apagar:** nenhuma skill apaga os seus arquivos ou backups.
- **Prometer demais:** se um arquivo não pôde ser lido, o relatório diz "não analisado".
- **Acessar a rede:** só `browser-research` acessa, nos domínios que você autorizar, e `backup-automation`, se o destino do backup for remoto.

Os scripts rodam no seu computador. O assistente de IA que você usa pode ler os resultados e os arquivos que você pedir para ele abrir, conforme as regras do serviço dele.

## Instalar só uma

```bash
npx skills add okauaalves/skills-cotidianas --skill privacy-scan
```

Sem o Node, copie a pasta da skill para `.claude/skills/` (Claude Code) ou `.agents/skills/` (Codex) no seu projeto.

**Precisa de:** Python 3.10 ou mais novo, sem pacotes extras. `backup-automation` também precisa do [restic](https://restic.net).

## Testes

```bash
python testar.py
```

Os testes cobrem nomes repetidos, movimentação interrompida, arquivo alterado durante a cópia, página bloqueada e retorno importado duas vezes. Os do backup só rodam por completo com o restic instalado.

## Travou em algum ponto?

[Abra uma issue](https://github.com/okauaalves/skills-cotidianas/issues) contando o que você pediu e o que esperava. Para mudar algo, veja [como contribuir](CONTRIBUTING.md).

Feito por [Kauã Vieira Alves](https://github.com/okauaalves). Licença [MIT](LICENSE).
