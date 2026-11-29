# Roteiro do vídeo (versão 3, 3 min 50 s)

Narração com voz neural pt-BR (Microsoft Antonio, via edge-tts), sem o nome do autor no texto falado; o nome aparece no letreiro.
Números conforme `apresentacao/evidencias.md` e `evaluation/results/melhoria-2026-11-29/README.md` (testes novos com referência visual, sem anotação quadro a quadro).

## 0:00 · Gancho
Tela: Demo do galpão processada pelo código atual, com letreiro de nome e disciplina.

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

## 2:31 · 27 vídeos novos e melhoria
Tela: Grade dos vídeos; cabeça descoberta; antes/depois (gorro azul e uniforme bege); cartão da superfície (capacete, gorro, touca); cartão de resultado; entregador de vermelho (limitação).

> Então fui atrás desse ponto cego, com vinte e sete vídeos novos: cabeça descoberta, boné, gorro, touca, roupas coloridas. Com a cabeça descoberta, o sistema acertou. Mas um gorro azul virava capacete, e um uniforme bege virava colete. A regra media só cor. Então eu ensinei o sistema a olhar a superfície. Capacete é plástico: muito saturado e liso. Gorro e touca são tecido, com trama. E colete tem pigmento vivo, não bege nem ferrugem. Nos vídeos de teste, o colete certo foi de quarenta e quatro para oitenta e oito por cento, e o capacete, de setenta e quatro para oitenta e três. Sem mudar nenhum veredito da avaliação original. O que resta é o vermelho: boné e camisa vermelhos ainda parecem equipamento.

## 3:23 · Conclusão
Tela: Cartão de conclusão.

> Resumindo: pose pré-treinada e processamento de imagens clássico, medindo cor, saturação e textura, verificam capacete e colete em tempo real, numa CPU comum. Os próximos passos: um classificador treinado para reconhecer a forma, e resolver o vermelho; e anotar os vídeos novos quadro a quadro, para transformar essa melhora em métrica. Sentinela do Trabalhador: um segundo par de olhos para quem trabalha.

## Depois de gravar

1. Envie ao YouTube como **Não listado** e copie o link.
2. Coloque o link em `docs/academico/resumo.html` e gere o PDF de novo.
3. No Moodle, envie o link e `docs/academico/resumo.pdf` até **30/11/2026 às 18:00**.
