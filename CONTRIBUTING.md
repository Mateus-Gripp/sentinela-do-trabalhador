[Projeto](README.md) / Contribuição

# Contribua com o Sentinela

Correções, melhorias de interface e exemplos reproduzíveis ajudam a evoluir o
projeto. Para relatar um problema, informe o comportamento esperado, o observado
e como reproduzi-lo.

## Prepare o ambiente

Os comandos partem da raiz do repositório. Use um ambiente virtual e instale as
dependências de desenvolvimento, que incluem as dependências do aplicativo.

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
```

</details>

## Valide a alteração

<details>
<summary><strong>Windows · PowerShell</strong></summary>

```powershell
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pytest -q
node --test tests/dashboard.test.cjs
```

</details>

<details>
<summary><strong>Linux ou macOS · Terminal</strong></summary>

```bash
.venv/bin/python -m ruff check .
.venv/bin/python -m pytest -q
node --test tests/dashboard.test.cjs
```

</details>

O [CI](.github/workflows/ci.yml) executa lint e testes em Python 3.10 e 3.12.
Os testes do painel usam o executor nativo do Node.js (Node 22 ou superior), sem
pacotes npm adicionais. Eles verificam as transições entre ausência provável,
estado inconclusivo e conformidade, incluindo os eventos apresentados ao usuário.
Para testar a operação, use o vídeo incluído e siga o [guia de execução](COMO_RODAR.md).

## Ajustes no detector

Ao alterar faixas de cor ou limites, registre a cena, a configuração e o efeito
observado. Separe vídeos de ajuste e de verificação e inclua situações de distância,
iluminação e oclusão diferentes.

Um resultado de demonstração não substitui uma avaliação de precisão. Os critérios
estão no [guia de detecção](docs/deteccao.md), e os parâmetros estão no
[guia de configuração](docs/configuracao.md).

## Alterações no painel

Confira abertura de vídeo, reprodução, configurações, zonas e tela cheia. Verifique
também a leitura em telas pequenas, o foco de teclado e os estados de carregamento,
conexão interrompida e ausência de pessoas.

A [direção visual](docs/design.md) reúne os critérios adotados. Distribua os avisos
de licença junto de novos recursos de terceiros.

## Apresente o resultado

No pull request, descreva o problema, a mudança de comportamento e a validação.
Inclua uma captura quando a alteração afetar a interface. Atualize os guias quando
mudar um comando, controle ou requisito.

Use nomes de funções e variáveis em inglês e comentários em português. Os
comentários devem explicar as decisões e medições relevantes para manter o código.

[Arquitetura](docs/arquitetura.md) · [API HTTP](docs/api.md) · [Segurança](SECURITY.md)
