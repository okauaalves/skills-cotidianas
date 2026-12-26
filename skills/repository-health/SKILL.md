---
name: repository-health
description: "Confere se outra pessoa conseguiria entender e rodar um projeto, olhando README, licença, exemplos, testes e links quebrados, e alerta sobre chaves e arquivos .env pelo nome. Use antes de publicar ou divulgar um repositório, ao revisar um README, ou quando perguntarem se um projeto está pronto para receber outras pessoas."
license: MIT
---

# Saúde do repositório

Responde a uma pergunta: outra pessoa conseguiria rodar a demonstração? A conferência é estática. Nada do repositório é instalado ou executado, porque ele pode ser de terceiros.

## Como fazer

1. Trabalhe em uma cópia local que a pessoa possa usar.
2. Rode:
   ```bash
   python scripts/checar.py PASTA_DO_PROJETO
   ```
3. Se existir `confira_antes_de_publicar`, comece por ali. O script olha só o nome do arquivo. Se for mesmo uma chave e o repositório já for público, apagar não basta: ela continua no histórico e deve ser trocada.
4. Mostre uma tabela com item, estado e evidência (arquivo e linha).
5. Sugira no máximo três correções, começando pela que mais atrapalha quem chega.

## Como ler os estados

- `presente`: a evidência existe. Um arquivo de teste encontrado não prova que o teste passa.
- `ausente`: o script procurou e não encontrou. Em `arquivos_citados`, há link para algo que não existe.
- `nao_verificado`: faltou permissão ou o arquivo não pôde ser lido. Não trate como ausente.

Não dê nota nem selo de segurança. Se a pessoa pedir correções, escreva a partir do que está no projeto e pergunte o que faltar.
