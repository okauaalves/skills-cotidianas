---
name: backup-automation
description: "Faz backup de uma pasta com o restic e prova que ela volta, restaurando uma amostra. Use quando a pessoa perguntar se consegue recuperar uma pasta, quiser fazer ou conferir um backup, ou desconfiar de que o backup dela não funciona. Precisa do restic instalado."
license: MIT
---

# Backup com prova de restauração

Um backup só vale se der para restaurar. Verificar o repositório e restaurar um arquivo são coisas diferentes, por isso o relatório separa as duas.

## Antes de começar

- O restic precisa estar instalado e o repositório já criado com `restic init`, pela própria pessoa.
- A senha fica fora da conversa. Peça que a pessoa defina `RESTIC_PASSWORD_FILE` ou `RESTIC_PASSWORD_COMMAND` no terminal dela. Se ela mandar a senha no chat, não use: sugira trocar.

## Como fazer

1. Combine a origem, o destino, o limite de espaço e um ou mais arquivos de amostra que a pessoa reconheça.
2. Confira antes de copiar:
   ```bash
   python scripts/backup.py planejar --origem PASTA --destino REPOSITORIO --limite-mb 2000
   ```
   Mostre os avisos. Se o estado for `bloqueado`, pare e explique.
3. Depois do sim da pessoa, copie:
   ```bash
   python scripts/backup.py copiar --origem PASTA --destino REPOSITORIO --limite-mb 2000 --amostra contratos/modelo.docx --relatorio backup.json
   ```
4. Prove a restauração em uma pasta temporária vazia:
   ```bash
   python scripts/backup.py provar backup.json
   ```
5. Informe o snapshot, o resultado de cada amostra e onde está a pasta de teste.

## Como contar o resultado

- `amostra_restaurada`: diga quantos arquivos foram testados. Não diga que o backup inteiro está garantido.
- `copia_parcial`: alguns arquivos não puderam ser lidos. Diga isso primeiro.
- `inconclusivo`: o arquivo mudou durante a cópia. Escolha outra amostra ou repita com o arquivo parado.
- `nao_comprovado`: trate como backup não confiável até entender o motivo.

A skill não apaga backups nem limpa snapshots antigos. A pasta de teste pode ser apagada pela pessoa depois de conferir.
