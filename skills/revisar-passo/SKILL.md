---
name: revisar-passo
description: "Mostra em que passo de um tutorial as pessoas travaram e sugere como reescrever a frase. Use quando a pessoa tiver retornos de quem testou um guia, tutorial, procedimento ou treinamento, perguntar por que ninguém consegue seguir as instruções dela, ou trouxer arquivos do Sem Sopro."
license: MIT
---

# Transformar uma dúvida em revisão

Quem escreveu "abra a pasta de sempre" sabe qual é a pasta. Quem está começando, não. Esta skill usa o registro de onde as pessoas travaram para corrigir a frase certa.

## Como fazer

1. Receba o guia e os retornos, no formato de `exemplos/guia.json` e `exemplos/retorno.json`. Se a pessoa só tiver anotações, monte os arquivos com ela, sem inventar eventos.
2. Rode:
   ```bash
   python scripts/agregar.py --guia guia.json retorno1.json retorno2.json
   ```
3. Siga a `acao` de cada passo:
   - `sugerir_com_a_dica`: reescreva a frase usando a informação da dica. "Abra a pasta de sempre" com a dica "Campanhas 2026" vira "Abra a pasta Campanhas 2026".
   - `perguntar_ao_autor`: falta a informação. Faça uma pergunta objetiva, como "Qual é o nome exato da pasta?".
   - `autor_escolhe_dica`: mostre as versões e pare. Não escolha por ele.
   - `resolver_acesso`: o texto está bom, falta permissão. Registre a pendência com o responsável.
4. Entregue cada sugestão assim:
   ```json
   {"passo":"p2","sugestao":"Abra a pasta Campanhas 2026","requerAprovacao":true}
   ```
5. Se o autor aprovar, crie uma revisão nova do guia (`rev` + 1), mantendo os ids das etapas e a versão antiga. Sugira testar com outra pessoa.

## Cuidados

- `sem_ajuda` é o sucesso declarado por quem testou. Diferencie de `com_dica`, `com_etapa_pulada` e `interrompida`.
- Não compare revisões se uma etapa mudou de sentido.
- `aguardando_guia` significa que falta a revisão certa do guia. Peça o arquivo.
- Não execute a tarefa descrita no guia e não edite o guia sem aprovação.
- Poucas sessões orientam a próxima versão, mas não provam que o guia funciona.
