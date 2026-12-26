---
name: revisar-sequencia
description: "Encontra pistas que se completam em prints diferentes, como a escola em um e a turma em outro, antes de publicar um carrossel. Use quando a pessoa for postar vários prints ou capturas de conversa e quiser proteger a identidade de alguém, ou quando receber um manifesto do Entrelinhas."
license: MIT
---

# Revisar uma sequência de prints

Cada print pode parecer seguro sozinho. O problema aparece na soma: a escola no primeiro e a turma no terceiro dizem quem é a pessoa.

## Formato de entrada

O script recebe só classes e ids. Nomes, textos e imagens ficam de fora, para que o dado que se quer proteger não circule.

```json
{"v":1,"grupo":"g1","visiveis":[["i1","p1","escola"],["i3","p2","turma"]]}
```

Cada pista é `[imagem, pista, classe]`. Classes aceitas: `escola`, `turma`, `horario`, `telefone`, `email`. Pistas já cobertas não entram na lista.

## Como fazer

1. Se a pessoa já tem o manifesto, use-o. Se não tem, peça que ela liste as pistas de cada print só pela classe, por exemplo "print 1: escola; print 3: turma". Não peça os prints nem os nomes.
2. Confirme que todos tratam da mesma pessoa ou situação. Se não, faça um manifesto por grupo e nunca cruze grupos.
3. Rode:
   ```bash
   python scripts/combinar.py manifesto.json
   ```
4. Transforme cada item de `rever` em uma pergunta:
   - `escola_turma`: "A escola aparece no print 1 e a turma no print 3. Quer cobrir qual delas?"
   - `telefone_em_varias` ou `email_em_varias`: revisar todas as ocorrências, porque cobrir só uma não resolve.
   - `confirmar_grupo`: há mais de uma indicação de escola. Pergunte se é a mesma e se os prints pertencem ao mesmo caso.
5. Depois que a pessoa cobrir algo, tire a pista do manifesto e rode de novo.

## Limites

- A decisão é de quem publica e depende de quem vai ver a postagem.
- Não tente descobrir quem é a pessoa nem pesquise as pistas.
- Lista vazia significa só que essas regras não encontraram combinação. Não diga que a postagem é anônima. Termine com "Revise as cópias antes de publicar".
- Recomende tarja opaca. Desfoque pode ser revertido.
