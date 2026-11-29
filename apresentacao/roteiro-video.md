# Roteiro do vídeo (versão 4, 3 min 46 s)

Narração com voz neural pt-BR (Microsoft Antonio, via edge-tts), sem o nome do autor no texto falado; o nome aparece no letreiro.
Números conforme `apresentacao/evidencias.md` e `evaluation/results/melhoria-2026-11-29/README.md` (testes novos com referência visual, sem anotação quadro a quadro).

## 0:00 · Gancho
Tela: Demo do galpão processada pelo código final, com letreiro de nome e disciplina.

> Uma câmera. Duas pessoas num corredor de armazém. Uma delas está sem colete. E o sistema percebe isso sozinho, em tempo real, rodando num notebook comum, sem placa de vídeo. Este é o Sentinela do Trabalhador.

## 0:17 · Problema
Tela: Slide 1.

> A NR-6 obriga o uso de equipamento de proteção individual. Mas, na prática, quem confere é um supervisor, de vez em quando. Enquanto isso, galpões e obras já têm câmeras gravando o dia inteiro, sem ninguém olhando. A ideia é transformar essas imagens num segundo par de olhos, que não se cansa.

## 0:39 · Como funciona
Tela: Slide 2.

> O segredo está na divisão de tarefas. Uma rede neural pré-treinada, o YOLO de pose, só encontra as pessoas e dezessete pontos do corpo. Ela não sabe o que é um colete. Quem decide é o processamento de imagens clássico. Ombros e quadril delimitam o tronco; os ombros estimam a cabeça. Ali, a imagem vai para o espaço de cor HSV, os tons de laranja, amarelo e vermelho são separados, e a morfologia fecha as falhas da faixa refletiva. Depois, uma limiarização: mais de nove por cento do tronco coberto, tem colete. Mais de vinte e quatro por cento da cabeça, com superfície lisa, tem capacete. E, para o alerta não piscar, cada pessoa é rastreada, e o veredito sai de um voto nas últimas seis análises.

## 1:28 · Ao vivo no galpão
Tela: Painel em tempo real; editor de zonas.

> Na tela, o resultado ao vivo. À direita, capacete e colete: verde. À esquerda, jaleco branco: o sistema marca sem colete, e conta há quanto tempo a pessoa está fora de conformidade. E dá para desenhar uma zona no chão, exigindo equipamentos só dentro dela.

## 1:48 · Ao vivo na obra
Tela: Painel com o vídeo da obra; zoom no braço da escavadeira (alerta falso).

> Agora, uma obra. Os dois trabalhadores estão protegidos, e o sistema confirma. Mas olhe para o fundo. O braço vermelho de uma escavadeira vira uma pessoa para o detector, sem capacete. Alerta falso. É o tipo de erro que só aparece quando a gente testa de verdade.

## 2:09 · Resultado histórico
Tela: Slide 3.

> E foi o que eu fiz. Em dois vídeos, com trezentos e sessenta e nove quadros e quatro pessoas, os vereditos estáveis bateram com a referência em todos os setecentos e trinta e oito pares. A pessoa de jaleco foi sinalizada em duzentos e onze de duzentos e onze quadros. Mas havia um ponto cego: ninguém ali estava sem capacete.

## 2:31 · 27 vídeos novos, superfície e rede
Tela: Grade; cabeça descoberta; antes/depois (gorro azul e uniforme bege); cartão da superfície; cartão da rede; resultado em três etapas; entregador de vermelho.

> Então fui atrás desse ponto cego, com vinte e sete vídeos novos. Com a cabeça descoberta, o sistema acertou. Mas um gorro azul virava capacete, e um uniforme bege virava colete: a regra media só cor. Primeiro, ensinei o sistema a olhar a superfície: capacete é plástico, saturado e liso; gorro e touca são tecido, com trama. Depois, treinei uma rede pequena, com uma base pública de canteiros de obra, que só pode vetar o que a cor aprovou. Nos vídeos de teste, que a rede nunca viu, o colete certo foi de quarenta e quatro para noventa e cinco por cento, e o capacete, de setenta e quatro para oitenta e sete. Sem mudar nenhum veredito da avaliação original. A camisa vermelha deixou de ser colete. O boné vermelho, ainda não.

## 3:21 · Conclusão
Tela: Cartão de conclusão.

> Resumindo: pose pré-treinada, processamento de imagens clássico e uma rede pequena de verificação já separam roupa comum de equipamento, em tempo real, numa CPU comum. Os próximos passos: mais bonés e chapéus no treino da rede, e anotar os vídeos novos quadro a quadro, para transformar essa melhora em métrica. Sentinela do Trabalhador: um segundo par de olhos para quem trabalha.

## Depois de gravar

1. Envie ao YouTube como **Não listado** e copie o link.
2. Coloque o link em `docs/academico/resumo.html` e gere o PDF de novo.
3. No Moodle, envie o link e `docs/academico/resumo.pdf` até **30/11/2026 às 18:00**.
