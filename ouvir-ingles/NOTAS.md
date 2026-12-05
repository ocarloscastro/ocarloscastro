# Notas do projeto Ouvir Inglês

Notas de bastidor: como o projeto está montado, o que já foi feito e por quê. O passo a passo de uso está no `LEIA-ME.md`.

## O que é

Um "YouGlish particular": busca uma palavra ou expressão nas legendas de vídeos do YouTube e toca o vídeo no momento em que ela é dita. É para uso pessoal (computador, tablet e celular), sem limite de buscas. Também mostra a pronúncia em sílabas e manda cards para o app de Flashcards.

São duas metades separadas:

- **Coleta** (Python, no computador Windows): baixa legendas e gera um índice em arquivos JSON.
- **Site** (um único HTML estático): carrega o índice inteiro no navegador e faz a busca ali mesmo. Não tem servidor nem banco de dados.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `baixar_legendas.py` | Todo o lado Python: lista os vídeos dos canais, baixa as legendas, monta o índice do site, busca palavras no YouTube (`--palavras`) e serve o site localmente (`--servir`). |
| `canais.csv` | Lista de canais (`handle,nome,sotaque,categoria`). O sotaque e a categoria valem para todos os vídeos do canal. |
| `1 - Baixar legendas.bat` | Instala as dependências e roda o script sem login. |
| `1b - Baixar legendas com login do Firefox.bat` | O mesmo, usando os cookies do Firefox (`--cookies-navegador firefox`). É o que está em uso. |
| `2 - Abrir no computador.bat` | Roda `--servir` (site em `localhost:8000` e na rede Wi-Fi). |
| `3 - Buscar palavras no YouTube.bat` | Pede palavras e roda `--palavras` com os cookies do Firefox. |
| `ferramentas/gerar_pronuncia.py` | Gera `site/pronuncia/*.json` a partir do `cmudict.dict` (CMU Pronouncing Dictionary). Só precisa rodar de novo para trocar a versão do dicionário. |
| `site/index.html` | O site inteiro: HTML, CSS e JavaScript num só arquivo. A versão aparece no rodapé (hoje: **Versão 9**). |
| `site/pronuncia/<letra>.json` | Pronúncias do CMU em ARPAbet, uma por palavra, separadas por letra inicial para o site baixar só o pedaço necessário. Tem a licença em `LICENSE-cmudict.txt`. |
| `site/manifest.webmanifest`, `site/icone.svg` | Permitem "Adicionar à tela inicial" no celular. |
| `cache/` (fora do git) | `cache/canais/`: lista de vídeos de cada canal. `cache/legendas/<id>.json`: legenda de cada vídeo, ou a marca de "sem legenda". É o que permite parar e continuar. |
| `site/dados/` (fora do git) | Índice gerado: `indice.json` mais as partes `parte-<hash>.json`. |

## Formato do índice

- `indice.json`: `{gerado, videos, frases, canais: [[nome, sotaque, categoria], ...], partes: ["parte-xxxx.json", ...]}`.
- Cada parte tem cerca de 6 MB: `{videos: [[id, titulo, canalIdx, auto, [[decisegundos, texto], ...]], ...]}`.
- O tempo vai em décimos de segundo (inteiro) para o arquivo ficar menor.
- O nome da parte leva um hash do conteúdo. Assim o navegador nunca usa uma parte velha do cache.
- Vídeos de `--palavras` entram num pseudocanal **"Busca no YouTube"** (sotaque Vários, categoria "Palavras buscadas"). Ele só aparece quando é usado.

## O que já foi feito

1. **Script de coleta** com dois caminhos de download:
   - caminho 1: `youtube-transcript-api`;
   - caminho 2: `yt-dlp`, com legendas json3.

   Quando um caminho é bloqueado, o script troca para o outro. Também tem login por cookies, ritmo aleatório, esperas progressivas quando o YouTube bloqueia e índice salvo a cada 25 vídeos.
2. **Site**:
   - filtros de sotaque e categoria;
   - player do YouTube com tocar/pausar (espaço), repetir (R), velocidade e anterior/próximo (setas);
   - legenda que acompanha o vídeo;
   - histórico de buscas;
   - link direto pela URL (`#palavra`);
   - layout de celular na ordem palavra → vídeo → legenda → botões.
3. **Pronúncia em sílabas** com a sílaba forte destacada (ex.: "wuht wil ha·puhn"). Vem do CMU; para palavras fora dele, sai do IPA do dictionaryapi.dev.
4. **Links** para o Cambridge (página do dicionário, não a de pronúncia) e para o YouGlish.
5. **Integração com os Flashcards**: o botão "+ Flashcard" manda palavra, frase e fonte (link do vídeo no segundo certo). O link pessoal fica só no `localStorage` de cada aparelho.
6. **Hospedagem no Cloudflare** (Workers com arquivos estáticos, enviados arrastando a pasta `site`).
7. **Palavras que faltavam** (versão 8):
   - formas parecidas quando não há resultado exato;
   - variantes faladas (*gotta* ↔ *got to* etc.);
   - modo `--palavras`.
9. **Modos de estudo** (versão 9, 5/12/2026):
   - Ditado (com média de acerto guardada no aparelho);
   - Shadowing com gravação da voz;
   - combinações comuns e frequência da palavra;
   - esconder legenda, mais contexto, traduzir frase e tour dos sotaques;
   - o Flashcard passou a levar a frase completa.
8. **88 canais.** Os 42 primeiros: notícias, aulas e humor. Os 46 novos, conferidos no YouTube em dezembro de 2026: tecnologia, humor, filmes e séries, animes e pronúncia. O padrão subiu para 40 vídeos por canal.

Situação em 5/12/2026: cerca de **945 vídeos** baixados. O download dos canais novos (cerca de 2.500 vídeos, 2 a 3 dias) está para começar ou começando.

**Verificação de segurança (5/12/2026).** Revisei os arquivos e os 16 commits até então, inclusive mensagens e autores.

- Não havia chaves, senhas, link dos Flashcards, e-mail, cookies nem o endereço real do site.
- Havia só duas coisas pessoais:
  - um nome de exemplo com o primeiro nome do dono no `LEIA-ME.md` (projeto `ouvir-ingles-…`);
  - links da sessão do Claude nas mensagens de commit.
- O repositório era público. O dono decidiu torná-lo **privado**, o que resolve os dois casos sem reescrever o histórico.

## Decisões e por quê

- **A coleta roda no computador, não na nuvem.** O YouTube responde "Sign in to confirm you're not a bot" para servidores na nuvem. No computador de casa funciona.
- **Site estático com o índice inteiro no navegador.** Não precisa de servidor, é de graça e a busca é instantânea. O preço é o download inicial do índice (alguns MB por parte).
- **Cloudflare em vez de artifact do Claude.** A página de artifact bloqueava o player do YouTube (iframe). O Cloudflare é grátis e aceita arrastar a pasta.
- **Ritmo lento e aleatório** (`PAUSA = 40–90 s`, um "café" de 5–10 min a cada 15–30 vídeos). Com ritmo rápido e fixo, o IP foi bloqueado. VPN (Chile) não resolveu. Foi ideia sua tirar o padrão; desde então o download é estável.
- **Cookies do Firefox com uma conta Google secundária.** Logado, o YouTube bloqueia menos. Chrome e Edge no Windows criptografam os cookies de um jeito que o yt-dlp não consegue ler. A conta secundária protege a conta principal (Premium) de qualquer suspeita.
- **`yt-dlp[default]` com deno/node e `remote_components ejs:github`.** As versões novas do YouTube exigem resolver um desafio em JavaScript para liberar as legendas.
- **"Sem legenda" é tentado de novo depois de 7 dias.** Às vezes é um bloqueio disfarçado, não falta de legenda de verdade.
- **O sotaque é do canal, não da pessoa.** Não existe dado confiável por falante. Por isso há canais "Vários".
- **Fila embaralhada** (semente fixa 42). O download intercala canais, e o site fica variado mesmo com o download pela metade.
- **A busca usa expressão regular sobre o texto normalizado** (sem acentos, minúsculo). Funciona para expressões ("kind of"), não só para palavras soltas. A ordem dos resultados é uma ocorrência por vídeo primeiro, com canais intercalados; a ordem é sorteada, mas fixa para cada termo.
- **Formas parecidas só quando não há resultado exato.** Assim não mistura "love" com "loving" quando "love" existe, e avisa quando usou formas parecidas.
- **A legenda só avança, nunca volta**, enquanto o vídeo toca. Antes ela às vezes mostrava o trecho anterior.
- **Cambridge vai para `/dictionary/english/`.** Você preferiu a definição à página só de pronúncia.
- **Pronúncia "respelled"** (estilo "wuht wil ha·puhn") em vez de só IPA. É mais fácil de ler, e o IPA continua ao lado.
- **O servidor local manda `Cache-Control: no-cache`, e a versão aparece no rodapé.** Uma vez o navegador mostrou o site velho depois de trocar o arquivo.
- **"Frase completa" (`fraseCompleta`)** junta trechos vizinhos da legenda até achar começo e fim pela pontuação (no máximo 4 trechos para cada lado), e depois recorta só a frase onde está a palavra.
  - Legenda automática não tem pontuação, então ali pega o trecho e um ou dois vizinhos.
  - Por isso a **frase aleatória prefere legendas feitas por pessoas**.
  - É a mesma frase usada no Ditado, no Shadowing, no Tour, no Traduzir e no Flashcard.
- **Ditado compara palavra por palavra** (maior subsequência comum).
  - Ignora pontuação, maiúsculas e hesitações ("uh", "um").
  - Trata números até 20 e escrito por extenso como iguais, e também as variantes faladas (*gonna* = *going to*).
  - Ditado sem nada digitado não entra na média.
- **A gravação do Shadowing fica só na memória da página.** Nada é enviado nem salvo. O navegador só libera o microfone em https ou localhost.
- **Combinações:** olham uma ou duas palavras antes e depois, inclusive no trecho vizinho, mas sem atravessar ponto final. Palavras muito comuns (artigos, pronomes, auxiliares) não contam sozinhas; por isso aparece *make a decision*, e não *a decision*. Só entram combinações que aparecem pelo menos 2 vezes, analisando no máximo 4.000 resultados.
- **Frequência:** ocorrências por milhão de palavras dos vídeos baixados. Muito comum é a partir de 200, comum a partir de 30, pouco comum a partir de 5. Com poucos vídeos, a medida é aproximada.
- **O link dos Flashcards nunca vai para o repositório.** Fica só no `localStorage`, e o site só aceita links do Google Apps Script com a chave.

## Como atualizar ou rodar cada parte

Esta é a parte técnica; o uso normal está no `LEIA-ME.md`.

- **Opções do script:** `--por-canal N`, `--canal HANDLE` (um canal só), `--atualizar` (força listar os vídeos novos), `--so-indice` (só remonta o índice a partir do cache), `--pausa MIN MAX`, `--metodo 1|2`, `--cookies-navegador firefox`, `--cookies arquivo.txt`, `--palavras "a, b"`, `--por-palavra N` (padrão 12), `--servir`, `--porta N`.
- **Ajustar o ritmo:** constantes `PAUSA`, `CAFE_A_CADA` e `CAFE` no começo do `baixar_legendas.py`. A lista de esperas em caso de bloqueio (`ESPERAS`, em minutos) fica dentro da função `baixar`.
- **Trocar o tamanho das partes do índice:** `TAMANHO_PARTE`.
- **Mexer no site:**
  - edite `site/index.html`;
  - aumente o número da versão nos dois lugares do rodapé (procure "Versão");
  - teste com o `2 - Abrir no computador.bat` (Ctrl+F5);
  - depois faça um novo deployment no Cloudflare.
- **Variantes faladas:** mapas `VARIANTES` e `REVERSO` em `montarRx` no `index.html`.
- **Formas parecidas:** função `flexionar`.
- **Cores dos sotaques:** objeto `CORES`. Sotaque sem cor fica cinza.
- **Dicionário de pronúncia:** baixe o `cmudict.dict` novo e rode `python ferramentas/gerar_pronuncia.py caminho/cmudict.dict`.
- **Testar sem YouTube:** dá para criar um `site/dados/` falso, com um `indice.json` e uma parte pequena, e abrir o site. Assim foram feitos os testes da versão 8.

## Próximos passos possíveis

- **Mais canais:** você está pesquisando. Dá para me mandar a lista para eu conferir os handles.
- **Atualização periódica:** o download pode rodar sozinho no Windows pelo Agendador de Tarefas (por exemplo, toda noite com `--atualizar`).
- **Índice mais leve:** com muitos milhares de vídeos, o primeiro carregamento no celular fica pesado. Dá para comprimir (gzip), carregar as partes sob demanda ou guardar o índice no IndexedDB.
- **Sotaque por vídeo:** permitir corrigir o sotaque de um vídeo específico (por exemplo, um convidado australiano num canal americano).
- **Favoritos:** marcar trechos bons para rever depois, além do Flashcard.
- **Revisar pelo vídeo:** uma aba que toca os trechos das palavras salvas nos Flashcards.
- **Diário de estudo:** palavras buscadas, minutos ouvidos e dias seguidos.
- **Busca por coringa ou exclusão:** por exemplo "make * mind" ou "-trailer".
- **Proteger o site:** o Cloudflare Access (grátis) deixa só o seu e-mail abrir o site.
- **Atualizar o yt-dlp com frequência:** o YouTube muda e o yt-dlp acompanha. O `.bat` já faz isso a cada execução.
