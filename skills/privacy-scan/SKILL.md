---
name: privacy-scan
description: "Aponta CPF, CNPJ, e-mail, telefone, CEP, cartão e senhas em arquivos de texto antes de enviar ou publicar, sem mostrar o dado encontrado. Use quando a pessoa for compartilhar logs, CSV, conversas exportadas ou código, falar em LGPD ou dados pessoais, ou perguntar se um arquivo pode ser enviado."
license: MIT
---

# Revisar dados pessoais

O relatório traz arquivo, linha e categoria, nunca o trecho. Assim o próprio relatório pode ser compartilhado sem vazar o dado.

## Como fazer

1. Confirme quais arquivos ou pastas a pessoa quer enviar.
2. Rode o script antes de abrir os arquivos, para que o conteúdo não entre na conversa sem necessidade:
   ```bash
   python scripts/revisar.py ARQUIVO_OU_PASTA
   ```
   Para limitar, use `--categorias cpf,email`.
3. Agrupe por arquivo e diga o que revisar primeiro: `chave`, `cpf` e `cartao`, depois o resto.
4. Se a pessoa disser que uma ocorrência é falsa, coloque só o id dela em um arquivo, um por linha, e use `--dispensas dispensas.txt`. A regra continua valendo para as outras. Quando o arquivo muda, a dispensa perde o efeito de propósito.
5. Rode de novo depois das correções.

## Limites

- Liste sempre `nao_analisados`. PDF, Word, planilhas e imagens não são lidos, e isso não quer dizer que estejam limpos.
- Nomes, endereços escritos por extenso e apelidos não são detectados. Lembre a pessoa de olhar esses pontos.
- `nada_encontrado` não é garantia. Não diga que o arquivo está anônimo ou de acordo com a LGPD.
- Não altere os originais. Se pedirem uma versão limpa, crie uma cópia.
