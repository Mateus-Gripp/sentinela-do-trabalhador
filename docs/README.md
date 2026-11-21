[Projeto](../README.md) / Documentação

# Um caminho para cada etapa

Comece com o vídeo incluído no projeto, conheça os controles do painel e avance
para os ajustes ou integrações de que precisar.

## Primeira execução

| Quero… | Abra este guia |
|---|---|
| Instalar e ver o painel funcionando | [Início rápido](../README.md#inicio-rapido) |
| Conferir requisitos e resolver um problema | [Guia de execução](../COMO_RODAR.md) |
| Assistir aos resultados antes de instalar | [Vídeos de demonstração](../demo/README.md) |
| Conhecer a interface no celular | [Prévia móvel](images/painel-monitoramento-mobile.png) |

## Uso e adaptação

| Assunto | O que o guia explica |
|---|---|
| [Configuração](configuracao.md) | Fontes de vídeo, parâmetros, arquivos locais e luvas experimentais |
| [Detecção de EPI](deteccao.md) | Pose, regiões de análise, critérios dos equipamentos e estados dos resultados |
| [Tempo real e desempenho](desempenho.md) | Diferença entre exibição e análise, modos de reprodução e medições incluídas |
| [GPU do Kaggle](../integrations/kaggle/README.md) | Preparação do notebook e conexão da análise remota ao painel local |

## Desenvolvimento

| Assunto | O que você encontra |
|---|---|
| [Arquitetura](arquitetura.md) | Módulos, responsabilidades e evolução do núcleo |
| [API HTTP](api.md) | Vídeo, estatísticas, zonas e contratos de integração |
| [Direção visual](design.md) | Sistema visual do painel e as 10 referências pesquisadas |
| [Contribuição](../CONTRIBUTING.md) | Ambiente de desenvolvimento, lint, testes e critérios de revisão |
| [Histórico de versões](../CHANGELOG.md) | Mudanças e medições registradas durante o desenvolvimento |
| [Avaliação reproduzível](../evaluation/README.md) | Evidência histórica e protocolo para novas avaliações |
| [Material acadêmico](academico/README.md) | Fontes da proposta e do relatório, entregas e pendências |
| [Relatório com programas fontes](academico/relatorio-com-fontes.pdf) | PDF único para a atividade de submissão, com código incorporado e prazo de 04/12/2026 às 23:57 |

## Entenda os arquivos locais

| Arquivo ou pasta | Para que serve |
|---|---|
| `settings_local.json` | Ajustes desta instalação; ignorado pelo Git |
| `zones.json` | Zonas desenhadas no painel; ignorado pelo Git |
| `output/` | Resultados e pacotes gerados; ignorado pelo Git |
| `demo/` | Exemplos distribuídos com o projeto |
| `docs/images/` | Imagens usadas na documentação |

O texto da [licença](../LICENSE), os [avisos de autoria](../NOTICE) e o
[canal para problemas de segurança](../SECURITY.md) ficam na raiz do projeto.
