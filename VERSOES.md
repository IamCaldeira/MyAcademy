# Etapas do MyAcademy

O projeto está organizado em 16 etapas, da listagem de pastas no terminal até o programa completo. É uma reconstrução em passos da evolução do código: cada etapa é um commit com uma tag, e roda sozinha com Python 3.9+.

## Como ver uma etapa

```
git checkout v0.5.0
python myacademy.py --pasta D:/SeusCursos
```

A v0.1.0 não usa `--pasta`: ela pergunta o caminho no terminal. Para voltar ao programa completo, use `git checkout main`.

Para ver o que mudou entre duas etapas: `git diff v0.4.0 v0.5.0`.

## As etapas

| Versão | O que muda | Conceitos usados |
|---|---|---|
| [v0.1.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.1.0) | Lista as subpastas no terminal | variáveis, input, if, for, os |
| [v0.2.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.2.0) | Lê cursos, aulas e arquivos de verdade (imprime no terminal) | funções, os.walk, expressões regulares, ordenação natural, agrupar arquivos, argparse |
| [v0.3.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.3.0) | Primeiro site: lista de cursos e páginas de curso | classes, HTTP, rotas, HTML gerado por texto, html.escape, ids de curso e aula |
| [v0.4.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.4.0) | Página de cada aula, anterior/próxima, texto .md | navegação anterior/próxima, listas, leitura de arquivos .md |
| [v0.5.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.5.0) | Toca o vídeo no navegador, com legendas | cabeçalhos HTTP, Range/206, ler arquivo em blocos, <video> e legendas |
| [v0.6.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.6.0) | Dados guardados em SQLite (não relê tudo toda vez) | SQL, tabelas, índices, UPSERT, threading.local, hash sha1 como identidade do conteúdo |
| [v0.7.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.7.0) | Salva onde você parou e marca como concluída | POST, JSON, JavaScript no navegador, fetch, retomar vídeo, marcar concluída |
| [v0.8.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.8.0) | Botão 'continuar de onde parou' e barras de progresso | JOIN/LEFT JOIN, SUM/CASE, porcentagens, <progress> |
| [v0.9.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.9.0) | Módulos/níveis detectados automaticamente | regra automática de módulos, agrupar listas, <details> |
| [v0.10.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.10.0) | Anotações presas ao instante do vídeo | formulários HTML, redirecionamento 303, links com ?t=segundos |
| [v0.11.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.11.0) | Tempo de estudo, meta diária e sequência de dias | datetime, tabela de estudo, metas, config, JS com setInterval |
| [v0.12.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.12.0) | Busca sem acento em cursos, aulas, textos, legendas e anotações | unicodedata, LIKE, indexar texto de .md e legendas |
| [v0.13.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.13.0) | Várias pastas/discos e dois modos de leitura | threads, Lock, cadastrar pastas, disco desconectado, modos 'cursos' e 'curso' |
| [v0.14.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.14.0) | Visual: CSS com tema claro/escuro | servir style.css, variáveis CSS, tema claro/escuro automático, layout responsivo |
| [v0.15.0](https://github.com/IamCaldeira/MyAcademy/tree/v0.15.0) | Logo, favicon, paleta da marca e banner ASCII no terminal | SVG inline, favicon, cores ANSI no terminal, paleta de marca |
| [v1.0.0](https://github.com/IamCaldeira/MyAcademy/tree/v1.0.0) | O programa completo atual (tema líquido, ranking, cache, etc.) + `iniciar_myacademy.bat` | tudo junto, em arquivo único |
