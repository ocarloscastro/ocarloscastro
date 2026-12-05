# Ouvir Inglês

O seu YouGlish particular: você digita uma palavra e ouve pessoas reais falando, em vídeos do YouTube, com sotaques de vários países. Não tem limite de buscas.

## Como funciona

1. O **script** (`baixar_legendas.py`) roda no seu computador, baixa as legendas dos canais listados em `canais.csv` e monta um índice.
2. O **site** (pasta `site`) busca nesse índice e toca o vídeo no momento exato em que a palavra é dita.
3. O botão **+ Flashcard** manda a palavra, a frase e o link do vídeo (no minuto certo) para o seu app de Flashcards.

As legendas precisam ser baixadas do seu computador porque o YouTube bloqueia esse download quando ele vem de servidores na nuvem.

## Passo 1: baixar as legendas (no computador)

Dê dois cliques em **`1 - Baixar legendas.bat`**.

- Na primeira vez, ele instala o que precisa (yt-dlp e youtube-transcript-api).
- Ele baixa **40 vídeos por canal** (são 88 canais). Isso leva **alguns dias**, porque ele espera de 40 a 90 segundos entre um vídeo e outro, e faz pausas maiores de vez em quando, para o YouTube não bloquear.
- **Pode fechar a janela a qualquer momento.** Na próxima vez, ele continua de onde parou.
- Se o YouTube pedir uma pausa, o script espera sozinho. Se o bloqueio continuar, tente de novo mais tarde.

Para baixar **mais vídeos**, abra o terminal nesta pasta e rode, por exemplo:

```
python baixar_legendas.py --por-canal 60
```

Para buscar os **vídeos novos** dos canais (o script já faz isso sozinho a cada 7 dias):

```
python baixar_legendas.py --atualizar
```

### Se o YouTube bloquear muito

O script tem dois caminhos para baixar as legendas. Quando um é bloqueado, ele passa sozinho para o outro (o **caminho 2** usa o yt-dlp). Só faz uma pausa quando os dois estão bloqueados.

Último recurso: usar o seu login do YouTube. O YouTube confia mais em quem está logado:

```
python baixar_legendas.py --cookies-navegador firefox
```

- Funciona melhor com o **Firefox** (logado no YouTube). O Chrome e o Edge no Windows costumam não deixar o yt-dlp ler o login.
- Outra opção: exportar um arquivo `cookies.txt` com uma extensão como "Get cookies.txt LOCALLY" e rodar `python baixar_legendas.py --cookies cookies.txt`.
- **Cuidado:** o YouTube pode estranhar uma conta fazendo muitos pedidos automáticos. Se puder, use uma conta Google secundária, e não a do YouTube Premium.

### Quando o site não achar uma palavra

Dê dois cliques em **`3 - Buscar palavras no YouTube.bat`** e digite as palavras separadas por vírgula, por exemplo `frenemy, draftsmen, gotta love`. Ele procura no YouTube vídeos que explicam essas palavras, baixa as legendas e atualiza o site. Esses vídeos aparecem na categoria **Palavras buscadas**.

O site também ajuda sozinho:

- Se não achar a forma exata, ele mostra **formas parecidas** (plural, passado, -ing: *draftsmen* acha *draftsman*) e avisa.
- Formas faladas são buscadas juntas: *gotta* acha *got to*, *gonna* acha *going to*, *wanna* acha *want to*.

## Passo 2: usar no computador

Dê dois cliques em **`2 - Abrir no computador.bat`**. O site abre em `http://localhost:8000`.

A janela também mostra um endereço como `http://192.168.0.10:8000`. Com ele, o **celular e o tablet abrem o site enquanto estiverem no mesmo Wi-Fi** e o computador estiver ligado.

## Passo 3: usar em qualquer lugar (celular e tablet)

Para abrir de qualquer lugar, publique a pasta **`site`** num hospedeiro gratuito. A sugestão é o **Cloudflare Pages**:

1. Crie uma conta grátis em **dash.cloudflare.com**.
2. Vá em **Workers & Pages → Create → Pages → Upload assets** (enviar arquivos).
3. Dê um nome ao projeto (por exemplo `ouvir-ingles-carlos`) e **arraste a pasta `site`**.
4. O site fica em `https://ouvir-ingles-carlos.pages.dev`.

Toda vez que baixar mais legendas, abra o projeto, clique em **Create deployment** (nova implantação) e arraste a pasta `site` de novo.

**Privacidade:** o site não tem nenhum dado pessoal, só legendas públicas do YouTube. O link dos Flashcards fica guardado só no aparelho. Se quiser que só você consiga abrir o site, ative o **Cloudflare Access** (grátis), na parte de Zero Trust, liberando só o seu e-mail.

**Como app:** no celular, abra o site no Chrome e toque em **⋮ → Adicionar à tela inicial**.

## Passo 4: conectar aos Flashcards

No site, abra **Conectar aos Flashcards** (fica embaixo dos botões) e cole o seu **link pessoal do app de Flashcards**, o mesmo que você usa para abrir a versão web (termina com `?k=` e a sua chave). Clique em **Salvar e testar**: deve aparecer quantos cards você tem.

Faça isso uma vez em cada aparelho (computador, celular e tablet).

Depois, ao ouvir uma palavra, toque em **+ Flashcard**. O card vai com:

- **palavra:** o que você pesquisou;
- **frase:** a frase do vídeo;
- **fonte:** o link do vídeo, já no minuto em que a palavra é dita.

A tradução é feita pelo próprio app de Flashcards, como nos outros cards.

## Adicionar ou tirar canais

Edite o **`canais.csv`** (dá para abrir no Bloco de Notas ou no Excel). Cada linha tem:

```
handle,nome,sotaque,categoria
FoilArmsandHog,Foil Arms and Hog,Irlanda,Humor e conversas
```

- **handle:** o que vem depois do `@` no endereço do canal (`youtube.com/@FoilArmsandHog`).
- **sotaque:** EUA, Reino Unido, Irlanda, Austrália, Nova Zelândia, Canadá, África do Sul, Índia, Nigéria, Singapura ou Vários. Pode criar outros, como Escócia ou Jamaica.
- **categoria:** Notícias, Aulas e palestras, Humor e conversas, Tecnologia, Filmes e séries, Animes, Pronúncia, ou outra que você quiser.

Depois rode o `1 - Baixar legendas.bat` de novo.

## Como estudar com o site

Depois de buscar uma palavra, aparecem:

- **Frequência:** de ●○○○ (rara) a ●●●● (muito comum) nos seus vídeos. Ajuda a decidir o que vale priorizar.
- **Combinações comuns:** as palavras que mais aparecem junto com a buscada (*make a decision*, *tough decision*). Toque numa delas para ouvir.
- **Esconder legenda:** ouça primeiro e toque na legenda para ver. Fica ligado até você desligar.
- **Mais contexto:** mostra mais trechos antes e depois da frase.
- **Traduzir frase:** abre a frase no Google Tradutor.
- **Tour dos sotaques:** toca a palavra em sequência, um vídeo de cada sotaque.

Embaixo da palavra ficam três modos:

- **Ouvir:** o normal, o vídeo segue tocando.
- **Ditado:** toca só a frase completa, sem legenda. Você escreve o que ouviu e toca em **Conferir** (ou Enter). Verde é o que acertou, vermelho é o que faltou, riscado é o que escreveu diferente. Sem busca, use **Frase aleatória**: ele prefere vídeos com legenda feita por pessoas, que têm frases completas.
- **Shadowing:** a frase completa se repete, com uma pausa para você repetir (ou sem pausa, para falar junto). Em **Gravar minha voz** você grava e compara: **Original e depois eu**. Use fone de ouvido. A gravação fica só no aparelho e some ao fechar a página. Só funciona pelo endereço do Cloudflare ou pelo `localhost`; pelo endereço de Wi-Fi (`192.168…`), o navegador não libera o microfone.

## Atalhos do site

- **← e →:** resultado anterior e próximo
- **R:** repetir o trecho
- **/:** ir para a busca

## Observações

- O sotaque é o do **canal**. Num canal de notícias também aparecem entrevistados de outros lugares.
- Legendas automáticas às vezes erram uma palavra. Se o trecho não bater, toque em **Próximo**.
- Com o **YouTube Premium**, deixe-se logado no YouTube no navegador para assistir sem anúncios.
