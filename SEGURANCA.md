# Desenvolvimento de Software Seguro aplicado à triagem de e-mails

## O que a aplicação faz hoje

Um e-mail pode revelar remetentes, destinatários, negociações, documentos, credenciais ou informações de saúde. Para fazer a predição, o servidor precisa apenas das medidas que o SVM aprendeu. Por isso, no modo de texto, o JavaScript calcula os atributos no navegador. Não há envio do corpo da mensagem, histórico em banco, armazenamento local intencional ou serviços externos de análise. A aplicação não registra o corpo das requisições. A página usa campos de texto e textContent para exibir resultados, sem interpretar o conteúdo colado como HTML.

Enviar apenas atributos reduz a exposição, mas **não garante anonimização**. A frequência de “george”, por exemplo, revela a presença de um nome. Combinações incomuns de palavras e contagens podem permitir correlação com outra fonte. O servidor ainda pode observar o IP e o horário em logs de acesso. A mensagem permanece visível no formulário até ser limpa ou a página ser fechada.

## Como tratar dados reais

Se fosse necessário coletar uma base própria, eu definiria a finalidade e a retenção antes da coleta. Excluiria cabeçalhos desnecessários, assinaturas e identificadores diretos como endereços, telefones e documentos em ambiente restrito. Para associar mensagens de um mesmo remetente na divisão entre treino e teste, usaria identificadores aleatórios com tabela de correspondência protegida e separada. Isso é pseudonimização e ainda permite reidentificação. Para divulgar métricas, usaria agregados, evitando grupos pequenos e combinações raras.

Há uma consequência para o modelo. Trocar um nome por um marcador muda as frequências e possivelmente as maiúsculas. Uma futura versão deve aplicar a mesma limpeza em treinamento e inferência, reavaliar a utilidade dos atributos pessoais e medir os efeitos sobre falsos positivos. Testaria especialmente mensagens curtas e de públicos diferentes. Só descartaria os textos originais após o processamento autorizado e conforme a política de retenção.
