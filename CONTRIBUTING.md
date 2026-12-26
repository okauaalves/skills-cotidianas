# Como contribuir

O jeito mais útil de ajudar é contar onde você travou. Abra uma issue com o pedido que fez ao assistente e o que esperava.

Para mudar uma skill:

1. Edite a pasta dela em `skills/`.
2. Se mudar o script, acrescente um teste que falhava antes.
3. Rode `python testar.py`.
4. Abra o pull request com um exemplo de uso.

Regras do projeto:

- Só biblioteca padrão do Python. Assim ninguém precisa instalar pacotes.
- Quem escreve ou move arquivos precisa mostrar a prévia e pedir aprovação.
- Exemplos e testes usam apenas dados inventados.
- `guia.py` existe em `revisar-passo` e em `project-handoff`. As cópias precisam ser iguais, e um teste confere isso.
