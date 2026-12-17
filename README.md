# Triagem de e-mails com o Spambase

Aplicação local de classificação binária. O FastAPI serve a página HTML, CSS e JavaScript e carrega uma única vez o pipeline exportado no notebook (padronização e SVM RBF).

## Execução local

```bash
uv sync --locked
uv run --locked pytest -q
uv run --locked uvicorn app.main:app --reload
```

O uv usa o Python 3.14 definido em `.python-version`, cria a pasta `.venv` e instala as versões registradas em `uv.lock`. Na primeira execução, pode baixar o interpretador e as bibliotecas. Os comandos com `uv run` dispensam ativação manual. Use `--reload` somente no desenvolvimento.

Para executar apenas o servidor sem instalar o grupo de desenvolvimento, use `uv run --locked --no-dev uvicorn app.main:app`. Mantenha `uv.lock` e `.python-version` no Git. Ao alterar dependências intencionalmente, atualize o lock com `uv lock` e repita os testes antes de publicar a mudança.

Abra [a interface local](http://127.0.0.1:8000/) pelo servidor. A rota [/docs](http://127.0.0.1:8000/docs) apresenta o contrato da API. Encerre com Ctrl+C.

## Demonstração


### Como testar os 57 atributos em CSV

1. Na [interface local](http://127.0.0.1:8000/), selecione **57 atributos (CSV)**.
2. Copie **uma linha por vez** dos exemplos abaixo e cole no campo de entrada.
3. Clique em **Classificar e-mail** e compare a previsão com o resultado indicado para o modelo incluído.

Use os valores originais na ordem do arquivo, separados por vírgulas e com ponto decimal. O pipeline já faz a padronização. Não inclua cabeçalho, vírgula no final ou a coluna `spam`.

#### Exemplo 1 · Spam

A linha 2 de `tests/holdout.csv`, contando o cabeçalho, deve retornar **Provável spam (classe 1)**.

```csv
0,0,0,0,0.63,0,0.31,0.63,0.31,0.63,0.31,0.31,0.31,0,0,0.31,0,0,3.18,0,0.31,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.135,0,0.135,0,0,3.537,40,191
```

#### Exemplo 2 · E-mail legítimo

A linha 365 do mesmo arquivo deve retornar **Provável e-mail legítimo (classe 0)**.

```csv
0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.07,0,0.07,0,0,0,0.07,0,0,0,0,0,0,0.07,0,0,0,0,0,0,0,0,0,0.104,0.324,0,0,0.011,4.411,28,1866
```

#### Por que remover a coluna 58?

O arquivo de teste inclui a resposta conhecida de cada mensagem. O modelo recebe os primeiros 57 valores para prever a classe. A última coluna serve para conferir se ele acertou.

| Posição | Significado |
|---|---|
| 1 a 48 | Frequências percentuais de palavras |
| 49 a 54 | Frequências percentuais de caracteres |
| 55 | Comprimento médio das sequências de maiúsculas |
| 56 | Comprimento da maior sequência de maiúsculas |
| 57 | Total de letras maiúsculas |
| 58 | Classe real, 0 para legítimo e 1 para spam. Exclua da entrada. |

Se a previsão divergir da classe real, você encontrou um erro de classificação. Se a interface rejeitar a entrada, confira se copiou somente uma linha com 57 números.

### Como a interface chama a API

O navegador consulta `GET /api/campos` e envia a `POST /api/predicao` um objeto JSON com a chave `atributos` e os 57 pares nome/valor. A API valida e ordena as colunas conforme `app/campos.json`. A resposta é `{"classe": 0}` ou `{"classe": 1}`. O pipeline aplica sua própria transformação. Envie valores originais.

A extração local segue a descrição da UCI. Considera palavras alfanuméricas ASCII sem distinção de caixa, calcula 48 frequências percentuais de palavras, seis de caracteres e três estatísticas das sequências de A a Z maiúsculas. Na ausência de maiúsculas usa zeros. O limite de texto é 100 mil unidades UTF-16. A interface não interpreta HTML, MIME ou anexos.

**Limitação importante.** Não há mensagens brutas pareadas na base para validar a equivalência exata do extrator. A avaliação abaixo cobre os vetores originais. Textos curtos, em português, sem maiúsculas ou de campanhas modernas podem ter resultado muito diferente. Uma previsão de classe 0 não comprova que o conteúdo é seguro.


**Limitação importante.** Textos curtos, em português, sem maiúsculas ou de campanhas modernas podem ter resultado muito diferente. **Uma previsão de classe 0 não comprova que o conteúdo é seguro.**

## Critérios de aceitação e substituição do modelo

`tests/holdout.csv` contém as 921 linhas reservadas no notebook. A primeira divisão de StratifiedGroupKFold com cinco partes, embaralhamento e semente 42 agrupou linhas pelo hash de X sem índice. A cópia fixa evita mudanças na avaliação por diferenças de versão ou indisponibilidade da UCI. Nunca use essas linhas nem seus perfis repetidos para treinar substitutos.

| Métrica | Regra inclusiva | Resultado do SVM | Motivo |
|---|---:|---:|---|
| F1 de spam | mínimo 88% | 90,20% | Manter o equilíbrio entre precisão e cobertura |
| Precisão de spam | mínimo 90% | 91,74% | Ao menos nove de cada dez alertas devem estar corretos |
| Revocação de spam | mínimo 85% | 88,71% | Deixar passar no máximo 15% dos spams |
| Falsos positivos entre legítimos | máximo 6% | 5,20% | Limitar a retenção indevida a 33 das 558 mensagens legítimas |

Os limites são decisões acadêmicas definidas após observar a referência, com pequena margem para variação. A comparação usa valores sem arredondamento. O SVM detectou 322 de 363 spams, reteve 29 legítimos e liberou 529 legítimos. Um classificador que aceitasse tudo acertaria 60,59% das mensagens e não detectaria spam algum.

Para exibir as métricas do modelo instalado, execute:

```bash
uv run --locked pytest -qs tests/test_modelo.py::test_desempenho
```

Para trocar o modelo, substitua apenas `app/spambase.joblib` por um pipeline confiável, ajustado com as mesmas colunas nomeadas e as classes 0 e 1. Rode `uv run --locked pytest -q` e reinicie o servidor somente se todos os testes passarem. A suíte inclui controles negativos com previsões constantes e testes da API. O fluxo em `.github/workflows/testes.yml` executa os testes em pushes e pull requests. Para bloquear uma implantação, torne o job **validar** obrigatório na proteção da branch e condicione a publicação ao sucesso desse job para o mesmo artefato. O projeto não publica automaticamente.

O uso repetido do holdout para aceitar versões pode induzir adaptação indireta a essa amostra. Reserve também dados recentes independentes para avaliar mudanças futuras e monitore a incidência de falsos positivos.

## Desenvolvimento de software seguro

Consulte [SEGURANCA.md](SEGURANCA.md) para a reflexão sobre privacidade, anonimização, riscos do modelo e controles de implantação.

## Dados e atribuição

Hopkins, M., Reeber, E., Forman, G. e Suermondt, J. (1999). [Spambase](https://doi.org/10.24432/C53G6X). UCI Machine Learning Repository, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O CSV é um subconjunto da base com cabeçalho e valores reformatados. O pipeline foi treinado sobre a partição complementar no notebook Spambase.
