# Roteiro da apresentação

Gerado por `gerar_slides.js`; edite o gerador para manter PPTX, HTML e fala coerentes.

## Slide 1

Fala (0:40): A NR-6 obriga o uso de EPI, mas em geral quem confere é uma pessoa olhando de tempos em tempos. Quando já existe uma câmera, o Sentinela do Trabalhador analisa o vídeo e diz, para cada pessoa, se ela está com colete e com capacete. Aqui, a pessoa de jaleco aparece como sem colete. As luvas existem como protótipo, mas não foram avaliadas, então não vou tratá-las como resultado.

Fontes: apresentacao/evidencias.md e evaluation/README.md. Captura histórica: não citar o '3s' do rótulo, calculado pelo contador antigo e anexado ao EPI. A revisão atual usa timestamps e mostra a duração da pessoa num rótulo separado. Imagem: recorte sem rodapé e painel com taxas de outra execução. Vídeo do Pexels (nº 10817415), licença do site; ver docs/academico/procedencia-videos.md.

## Slide 2

Fala (1:20): A rede neural só encontra a pessoa e 17 pontos do corpo; ela não sabe o que é um colete. A decisão é nossa, com PDI clássico. Pelos ombros e quadris recortamos o tronco; pelos ombros estimamos a cabeça. No tronco, suavizamos, passamos para HSV, segmentamos laranja, amarelo e vermelho e fechamos os buracos do refletivo com morfologia. Na cabeça, retiramos pele e cabelo e só aceitamos cor de superfície lisa, medida pelo desvio padrão. A decisão é uma limiarização da fração coberta, e um voto nas últimas seis análises evita que o rótulo pisque.

Nota: com a janela cheia, 3 leituras em 6 bastam para 'presente'. Na revisão atual, regiões indisponíveis de colete/capacete ficam não avaliadas e limpam o histórico do equipamento. Entrada do modelo: o processamento de arquivo escolhe 768 ou 1280 px; na configuração padrão, o painel usa 768 px em tempo real (o menor entre INPUT_SIZE e INPUT_SIZE_NEAR) e 1280 px quadro a quadro. Fontes: apresentacao/evidencias.md e evaluation/README.md.

## Slide 3

Fala (1:00): Avaliamos dois vídeos processados como arquivo. O registro histórico declara que eles não foram usados no ajuste, mas não há trilha completa para conferir essa separação. São 369 quadros e quatro pessoas. Em cada quadro, o protocolo atribuiu as duas maiores caixas às pessoas da esquerda e da direita; não havia caixas de referência independentes para validar essa associação. Nesses 738 pares atribuídos, a pessoa de jaleco foi sinalizada sem colete em 211 de 211 quadros, e ninguém de colete gerou alarme de colete. Mas leiam o quadro amarelo: não havia ninguém sem capacete, então só sabemos que o sistema reconhece o capacete presente. E todos os casos sem colete vêm de uma única pessoa. É concordância nos pares atribuídos nessas cenas, não uma taxa de acerto geral. E depois das correções eu rodei o mesmo protocolo de novo com o código atual: deu exatamente o mesmo resultado.

Nota: matriz completa (positivo = sem colete): TP 211, FP 0, FN 0, TN 527. Capacete: recall de ausência indefinido. Como conferir: python3 -m evaluation.evaluate historical reconta os JSON preservados; python3 -m evaluation.rerun reexecuta o protocolo com o código atual (resultado em evaluation/results/current/, pontuações idênticas, diferença máxima 0,0). Novas avaliações exigem referências explícitas; ver evaluation/README.md. Não citar o tempo da captura histórica como resultado quantitativo. Fontes: apresentacao/evidencias.md e evaluation/README.md.

## Slide 4

Fala (0:55): Agora o que deu errado, separando três camadas. Primeiro, erro de localização: na obra, o braço de uma escavadeira foi tomado por pessoa pelo detector. Depois, as regras de cor processaram essa caixa falsa: a cor passou como colete, não havia capacete, e veio o alarme falso. No processamento do arquivo a 768 px, a mesma entrada que o painel ao vivo usa na configuração padrão, isso aconteceu em 13 de 158 quadros; com a entrada automática, em 2. O painel ao vivo em si não foi medido. O voto não segurou porque o objeto aparece em rajadas curtas: cada rajada abre uma trilha nova, e uma trilha nova decide com a primeira leitura. O segundo ponto é de classificação, não de localização: no galpão a 1280 px, a regra de cor errou o colete do jaleco em 2 leituras brutas, e o voto corrigiu as duas, sem erro no resultado estabilizado. A causa é a margem estreita do colete: no galpão, a 768 px, o jaleco chegou a 0,088 e o colete amarelo-limão começou em 0,103, com limiar 0,090.

Nota: obra a 768 px, extras em 3 trilhas (análises 99; 114–122; 142–151). O voto também criou 1 alerta (análise 151) e removeu 1 (obra 1280). A revisão documental corrigiu a divergência do galpão: dois alertas falsos a 1280 px. Rostos pixelados na cópia apresentacao/img; o detalhe ampliado vem da mesma cópia; vídeo do Pexels (nº 8965526), licença do site (fontes em evidencias.md). Fontes: apresentacao/evidencias.md e evaluation/README.md.

## Slide 5

Fala (0:35): Tudo roda em CPU de notebook. A 768 px, cada análise leva cerca de 190 ms, umas cinco por segundo se forem em série; a 1280 px, mais que o dobro. Quase todo o custo é da rede. Para o vídeo não travar, entre uma análise e outra o desenho segue a pessoa por fluxo óptico de Lucas–Kanade, mas o veredito só muda quando chega uma análise nova.

Nota: não misturar esta medição com as 8–9 análises/s da demonstração nem com a tabela do CHANGELOG. GPU remota (≈ 11–12/s, sem dados brutos) só se perguntarem (reserva R3). Fontes: apresentacao/evidencias.md e evaluation/README.md.

## Slide 6

Fala (0:50): A amostra histórica não tinha ninguém sem capacete, então testei 27 vídeos novos, separados antes de qualquer ajuste: 8 para ajuste e 19 só para teste. Com a regra só de cor, gorro azul virava capacete e uniforme bege virava colete. Acrescentei medidas de superfície, saturação e textura, e uma rede pequena que só pode vetar o que a cor aprovou, treinada com bases públicas e com quase seiscentos bonés como exemplos negativos. Nos vídeos de teste, o colete foi de 44 para 95 por cento e o capacete de 74 para 91, e a avaliação original não mudou. É concordância com referência visual por vídeo, não taxa de acerto.

Nota: um vídeo piorou (capacete ajustado com as mãos, 58% → 37%). A rede de cabeça com bonés só julga com nariz e os dois olhos visíveis; de costas ela confundia o capacete do galpão com boné (171 pares mudavam). Fontes: evaluation/results/melhoria-2026-11-29/README.md, models/README.md.

## Slide 7

Fala (0:30): Em resumo: com pose, PDI clássico e uma rede pequena que só veta, o sistema confere capacete e colete em CPU comum. A avaliação histórica coincidiu com a referência e continuou igual na revisão final; os testes novos mostraram onde a cor falhava e quanto a superfície e a rede corrigiram. Os próximos passos são anotar os vídeos novos quadro a quadro, para ter taxas de acerto, ampliar o treino com capacetes de lado e só alertar quando a trilha tiver algumas análises. Obrigado.

Fontes: apresentacao/evidencias.md e evaluation/README.md.  Depois deste slide vêm 4 slides de reserva, só para perguntas.

## Slide 8

Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.  Comando da recontagem em apresentacao/evidencias.md.

## Slide 9

Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.  A captura do sistema mostrava 9 análises/s, provavelmente da mesma execução de demonstração (o JSON registra mediana 8).

## Slide 10

Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md.

## Slide 11

Reserva. Fontes: apresentacao/evidencias.md e evaluation/README.md. Capturas antigas usam o contador anterior e anexavam os segundos ao rótulo do EPI; a revisão atual mostra a duração da pessoa num rótulo separado (PESSOA NAO CONFORME).
