<p align="center">
  <img src="assets/cabecalho.svg" alt="MyAcademy: seus cursos em vídeo, 100% offline" width="100%">
</p>

# MyAcademy

Uma plataforma de estudos para os cursos em vídeo que estão no seu computador. Você aponta a pasta dos cursos e o MyAcademy monta a biblioteca no navegador, guarda onde você parou e acompanha o seu progresso.

Funciona sem internet, e seus vídeos, anotações e histórico ficam na sua máquina. É um único arquivo Python, sem bibliotecas para instalar.

<p align="center">
  <a href="https://iamcaldeira.github.io/simulador-myacademy/index.html">
    <img src="assets/readme/botao-simulador.svg" alt="Abrir o simulador do MyAcademy" width="420">
  </a>
</p>

![Tela inicial do MyAcademy, com a meta do dia, a aula para continuar e os cursos em andamento](assets/capturas/01-inicio.png)

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-play-72.svg" width="32" height="32" align="top" alt=""> Como funciona

<img src="assets/readme/fluxo.svg" alt="Aponte a pasta dos cursos, estude e acompanhe o seu progresso" width="100%">

> Os cursos, as anotações e o histórico das capturas são fictícios, criados só para demonstração.

### <img src="assets/readme/icone-modulos-262.svg" width="26" height="26" align="top" alt=""> 1. Escolha o curso

Cada curso mostra o percentual concluído, os módulos, as aulas e o que falta assistir.

![Página de um curso, com 34% concluído e a lista de módulos e aulas](assets/capturas/02-curso.png)

### <img src="assets/readme/icone-play-72.svg" width="26" height="26" align="top" alt=""> 2. Assista à aula

O player tem legenda, controle de velocidade e marcas das suas anotações na linha do tempo. Ao lado fica a lista de aulas do curso.

![Player com um vídeo legendado e a lista de aulas ao lado](assets/capturas/03-player.png)

### <img src="assets/readme/icone-nota-44.svg" width="26" height="26" align="top" alt=""> 3. Revise as anotações

As anotações e os marcadores ficam reunidos por curso e aula. Clique no horário para abrir o vídeo naquele momento, ou exporte tudo em Markdown.

![Tela de anotações organizadas por curso, com o horário de cada uma](assets/capturas/04-anotacoes.png)

### <img src="assets/readme/icone-meta-12.svg" width="26" height="26" align="top" alt=""> 4. Acompanhe o estudo

Veja a meta do dia, a sequência de dias, a semana e o calendário dos últimos meses.

![Painel de estudo com meta diária, sequência, gráfico da semana e calendário](assets/capturas/05-estudo.png)

### <img src="assets/readme/icone-tema-286.svg" width="26" height="26" align="top" alt=""> Tema escuro

![Tela inicial no tema escuro](assets/capturas/06-tema-escuro.png)

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-estrela-44.svg" width="32" height="32" align="top" alt=""> Recursos

<img src="assets/readme/recursos.svg" alt="Recursos do MyAcademy, detalhados na lista abaixo" width="100%">

<details>
<summary>Ver os recursos em texto</summary>

- **Continuar de onde parou:** o ponto do vídeo é salvo automaticamente.
- **Progresso:** por aula, módulo, curso e biblioteca.
- **Módulos automáticos:** a estrutura de pastas vira módulos e aulas.
- **Anotações e marcadores:** ligados ao minuto do vídeo, com exportação em Markdown.
- **Metas de estudo:** meta diária, sequência de dias, calendário e tempo por curso.
- **Busca:** em cursos, aulas, anotações, textos, atividades e legendas, com ou sem acentos.
- **Várias pastas e discos:** se um disco for desconectado, o progresso e as anotações continuam disponíveis.
- **Backup:** uma cópia do banco de dados com um clique.
- **Aparência:** temas claro, escuro e automático, com efeito de vidro opcional.

</details>

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-instalar-216.svg" width="32" height="32" align="top" alt=""> Instalação

Você precisa de:

- [Python](https://www.python.org/downloads/) 3.9 ou superior. No Windows, marque a opção **Add python.exe to PATH** durante a instalação.
- Um navegador atual. A refração do efeito de vidro só aparece no Chrome, no Edge e em outros navegadores Chromium.

Depois:

1. Baixe o `myacademy.py` e, no Windows, também o `iniciar_myacademy.bat`. Deixe os dois na mesma pasta.
2. No Windows, dê um duplo clique no `iniciar_myacademy.bat`. No Linux ou no macOS, rode no terminal:

   ```
   python3 myacademy.py
   ```

3. O navegador abre em `http://localhost:8765`.
4. Em **Configurações**, adicione a pasta dos cursos e escolha como ela deve ser lida:
   - **Cada subpasta é um curso:** para uma pasta com vários cursos.
   - **Esta pasta já é o curso:** para a pasta de um único curso.

Para encerrar, feche a janela do terminal ou pressione `Ctrl+C`.

### Opções de linha de comando

| Opção | O que faz |
|---|---|
| `--pasta CAMINHO` | cadastra uma pasta de cursos ao iniciar |
| `--porta N` | muda a porta (padrão: 8765) |
| `--rede` | permite o acesso por outros aparelhos da rede local |
| `--nao-abrir` | não abre o navegador automaticamente |

> **Atenção com `--rede`:** não há senha. Qualquer pessoa na mesma rede pode ver os cursos e as anotações e alterar os seus dados. Use apenas em redes de confiança.

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-pasta-190.svg" width="32" height="32" align="top" alt=""> Organização das pastas

```
Cursos/
└── Nome do Curso/
    ├── HEAD.md                      (descrição do curso, opcional)
    ├── 01 - Módulo/
    │   ├── 01 - Aula/
    │   │   ├── 01 - Video.mp4
    │   │   ├── 01 - Video.pt-BR.vtt (legenda, opcional)
    │   │   ├── 01 - Video.md        (texto de apoio, opcional)
    │   │   └── 02 - Leitura.md
    │   └── 02 - Aula/
    └── 02 - Outro Módulo/
```

- **Formatos reconhecidos:** vídeos `.mp4`, `.m4v` e `.webm`; legendas `.vtt`; textos `.md`; atividades `.html` e `.htm`.
- **Etapas:** arquivos com o mesmo nome (vídeo, legenda, texto) formam uma única etapa.
- **Ordem:** o número no começo do nome (`01 - `) define a ordem e não aparece nos títulos de cursos, módulos, aulas e etapas.
- **Módulos:** só existem quando há pastas dentro de pastas. Em um curso com módulos, as aulas soltas ficam em "Outras aulas".

### O que preserva o progresso

O progresso e as anotações são reconhecidos pelo nome da pasta da aula, pelo nome dos arquivos e pelo tamanho deles, e não pelo caminho completo.

| Pode fazer | Faz perder a ligação com o progresso |
|---|---|
| mover a biblioteca para outro lugar ou disco | renomear a pasta da aula (trocar só o número do começo não conta) |
| renomear a pasta do curso ou do módulo | renomear um arquivo, inclusive o número dele |
| | adicionar, remover ou alterar arquivos dentro da pasta da aula |

Se a pasta mudar de lugar ou o disco mudar de letra, use **Alterar caminho** em Configurações.

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-teclado-262.svg" width="32" height="32" align="top" alt=""> Atalhos no player

| Tecla | Ação |
|---|---|
| `Espaço` ou `K` | pausar e continuar |
| `←` `→` | voltar e avançar 5 s |
| `J` `L` | voltar e avançar 10 s |
| `F` | tela cheia |
| `M` | tirar e voltar o som |
| `C` | mostrar e ocultar a legenda |
| `[` `]` | diminuir e aumentar a velocidade |
| `N` `P` | próxima etapa e etapa anterior |
| `A` | anotar (pausa o vídeo) |
| `B` | marcar o momento atual |
| `/` | buscar |

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-dados-158.svg" width="32" height="32" align="top" alt=""> Seus dados

Tudo fica no arquivo `myacademy.db` (SQLite), criado ao lado do programa.

- **Fazer backup:** em Configurações, clique em **Baixar backup agora**.
- **Restaurar:** feche o programa, apague `myacademy.db-wal` e `myacademy.db-shm` (se existirem) e coloque a cópia no lugar do arquivo, com o nome `myacademy.db`.
- **Recomeçar do zero:** feche o programa e apague os três arquivos.

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-ajuda-12.svg" width="32" height="32" align="top" alt=""> Solução de problemas

| Problema | O que fazer |
|---|---|
| "Pasta não encontrada" | Confira se o disco está conectado. Ao reconectar, a leitura volta sozinha. Se o caminho mudou, use **Alterar caminho**. |
| Um curso ou arquivo novo não aparece | Em Configurações, clique em **Atualizar**. |
| A página não abre ou mostra dados inesperados | Veja se há outra janela do MyAcademy aberta. Feche-a ou use outra porta: `--porta 8766`. |
| O botão **Procurar...** não funciona | Digite ou cole o caminho da pasta no campo. No Linux e no macOS, prefira sempre digitar. |
| Vídeo não toca | O navegador precisa suportar o formato. MP4 com H.264 e AAC funciona na maioria deles. |
| Códigos estranhos no terminal | Use o Windows Terminal ou defina a variável `NO_COLOR=1`. |

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-codigo-100.svg" width="32" height="32" align="top" alt=""> Como foi feito

- **Servidor:** Python com a biblioteca padrão (`http.server`), com suporte a requisições parciais para avançar e voltar nos vídeos.
- **Dados:** SQLite, com busca de texto completo (FTS5) quando disponível.
- **Interface:** HTML, CSS e JavaScript puros, sem framework, incluindo os leitores de Markdown e de legendas.
- **Distribuição:** código, estilos, fontes e ícones em um único arquivo.
- **Identificação do conteúdo:** a duração é lida direto do arquivo MP4, e o progresso segue o conteúdo mesmo quando a biblioteca muda de lugar.

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-estrela-286.svg" width="32" height="32" align="top" alt=""> Créditos

- [Font Awesome Free](https://fontawesome.com/license/free): ícones sob CC BY 4.0, fontes sob SIL OFL 1.1 e código sob MIT.
- Plus Jakarta Sans e Fraunces: fontes sob SIL OFL 1.1.

<img src="assets/readme/divisor.svg" alt="" width="100%">

## <img src="assets/readme/icone-etapas-140.svg" width="32" height="32" align="top" alt=""> Etapas do projeto

Veja em [VERSOES.md](VERSOES.md) como o programa foi organizado em 16 etapas.
