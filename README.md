# Avatar Arena — jogo interativo para TikTok LIVE

Transforme as interações da sua transmissão em uma arena multiplayer: espectadores entram com seus avatares, crescem ao interagir e disputam o topo. Avatares maiores podem engolir os menores; quem é eliminado pode voltar com uma nova interação.

![Demonstração do Avatar Arena](docs/screenshots/demo.gif)

## O que acontece na LIVE

| Interação | Efeito no jogo |
|---|---|
| Curtida identificada | O avatar do espectador entra na arena ou cresce |
| Curtida sem autor identificado | Aumenta o personagem coletivo **Torcida da live** |
| Comentário | O avatar entra ou cresce um pouco |
| Presente | O avatar recebe um impulso de tamanho |
| Entrada na LIVE | O avatar entra na arena |
| Novo seguidor | O avatar entra na arena |

O TikTok pode enviar curtidas agrupadas sem informar quem as enviou. Quando isso acontece, o jogo atribui a interação à **Torcida da live** em vez de inventar um espectador.

## Requisitos

- Windows 10 ou 11 recomendado.
- Python **3.10 ou superior**.
- Microsoft Edge WebView2 Runtime para a janela de aplicativo (normalmente já instalado no Windows 10/11). Se o `pywebview` não estiver instalado ou a janela desktop não abrir, o inicializador abre o jogo automaticamente no navegador padrão.
- Conexão com a internet para receber os eventos do TikTok LIVE.
- Uma LIVE pública ativa no perfil que será conectado.

A integração com TikTok usa a biblioteca comunitária `TikTokLive` e o pacote `websockets`. O Node.js não é necessário.

## Instalação no Windows

1. Baixe este repositório pelo botão **Code → Download ZIP** no GitHub e extraia a pasta.
2. Abra o PowerShell dentro da pasta extraída.
3. Instale as dependências:

   ```powershell
python -m pip install -r requirements.txt
```

4. Inicie o jogo:

   - `start.bat` abre o modo horizontal.
   - `start-portrait.bat` abre a composição vertical 9:16 para captura no OBS.
   - `python launch.py --browser` força a abertura no navegador, sem depender de `pywebview`.

Se aparecer `No module named 'webview'`, atualize o fork para a versão mais recente. O inicializador atualizado abre o jogo no navegador automaticamente. Para instalar a janela desktop, execute `python -m pip install pywebview` usando o mesmo comando `python` que inicia o projeto.

Não é preciso instalar Node.js nem configurar um projeto no TikTok Developers.

## Conectar à sua LIVE

1. Inicie a sua transmissão no TikTok.
2. Abra o Avatar Arena.
3. No painel **Conexão com TikTok LIVE**, informe o usuário do perfil que está transmitindo. Exemplos: `@seucanal` ou `seucanal`.
4. Clique em **Conectar à LIVE**.
5. Aguarde o estado mudar para **TikTok LIVE: conectado**.
6. No OBS, adicione uma fonte **Captura de janela** e selecione a janela do Avatar Arena. Para uma transmissão vertical, use `start-portrait.bat`.

O nome de usuário é o identificador do perfil que está AO VIVO, não o nome de quem está assistindo. Para uma LIVE pública, a ponte não pede sua senha, cookie ou QR code.

## Testar sem uma LIVE

O jogo tem modo de demonstração para testar a arena antes de conectar uma transmissão.

- Os botões na parte inferior simulam curtidas, comentários, presentes e participantes.
- Esses botões afetam somente o jogo; **não enviam curtidas, comentários ou presentes ao TikTok**.
- `?demo=1` força a demonstração local e não conecta a ponte.

Para abrir pelo navegador sem a janela WebView2:

```powershell
python launch.py --server-only --port 8090
```

Depois, abra `http://127.0.0.1:8090/index.html?demo=1` no navegador.

## Regras e configurações

- O primeiro evento de um espectador pode colocá-lo na arena; novas interações fazem o avatar crescer.
- Comentários têm intervalo de crescimento para reduzir spam.
- Presentes dão impulsos de tamanho configuráveis.
- Avatares com diferença suficiente de tamanho podem engolir os menores.
- A massa dos maiores diminui gradualmente e existe um limite máximo, evitando que uma pessoa domine indefinidamente.
- A cada rodada, o jogo registra o campeão e os títulos na galeria local.
- Velocidade, aceleração por atividade, absorção, redução de tamanho, inteligência de perseguição, quantidade máxima de avatares e duração da rodada podem ser ajustadas na interface.

## Arquitetura

O jogo original usa Canvas 2D e módulos JavaScript sem etapa de compilação. O motor da arena continua independente da plataforma. A ponte Python recebe eventos do TikTok LIVE e os converte para o formato de eventos do jogo.

```text
TikTok LIVE
    │ eventos de curtida, comentário, presente, entrada e seguidor
    ▼
bridge/tiktok_bridge.py  — cliente TikTokLive
    │ WebSocket local: 127.0.0.1:8765
    ▼
arena-bridge.mjs        — recebe os eventos e controla a demonstração
    ▼
arena-engine.mjs        — regras, movimento, colisões e crescimento
    ▼
arena-render.mjs        — Canvas 2D
    ▼
index.html               — painel e tela do jogo
```

Arquivos principais:

| Arquivo | Função |
|---|---|
| `bridge/tiktok_bridge.py` | Conecta à LIVE e publica os eventos em WebSocket local |
| `launch.py` | Inicializa a interface, a ponte e o servidor local |
| `arena-bridge.mjs` | Recebe os eventos do TikTok ou gera eventos locais de demonstração |
| `arena-engine.mjs` | Regras, movimento, crescimento, colisões e eliminação |
| `arena-render.mjs` | Renderização da arena em Canvas 2D |
| `arena-rounds.mjs` | Rodadas, títulos e galeria de campeões |
| `arena-speech.mjs` | Narração em português do Brasil |
| `arena-i18n.mjs` | Textos da interface em pt-BR |

## Diagnóstico

Use o botão **Diagnóstico** no painel do jogo. Ele mostra se a ponte local está ativa, o usuário configurado, se as dependências estão instaladas e as últimas linhas do log.

O arquivo de log fica em `bridge/tiktok-bridge.log`.

Problemas comuns:

- **Dependências ausentes:** execute novamente `python -m pip install -r requirements.txt`.
- **Usuário inválido:** informe o @ do perfil, sem espaços.
- **LIVE não conecta:** confirme que o perfil está ao vivo, tente novamente e consulte o log. A biblioteca comunitária pode deixar de funcionar temporariamente após mudanças no TikTok ou no serviço de assinatura.
- **Porta 8765 ocupada:** feche outra instância do Avatar Arena antes de iniciar uma nova.

## Limitações e aviso importante

A conexão usa [TikTokLive](https://pypi.org/project/TikTokLive/), uma biblioteca comunitária **não oficial**, baseada em engenharia reversa do protocolo de LIVE. Ela não é uma API oficial do TikTok e pode parar de funcionar quando a plataforma alterar seus protocolos ou controles. Por padrão, a biblioteca usa o serviço de assinatura hospedado **Euler Stream** (`api.eulerstream.com`); para salas públicas, uma chave própria não é necessária para começar, mas há limites de uso. Uma chave pode aumentar esses limites e pode ser informada por `TIKTOK_SIGN_API_KEY` ou `SIGN_API_KEY` como variável de ambiente. O repositório fixa `TikTokLive==7.0.1` para tornar a instalação reproduzível; isso não é uma garantia de disponibilidade.

A disponibilidade de curtidas com identificação individual depende dos dados enviados pelo TikTok. Quando o evento não inclui o autor, o jogo usa o personagem coletivo da torcida. O projeto não deve ser usado para fabricar interações ou simular atividade real na plataforma.

Confira os termos e as regras atuais do TikTok antes de transmitir ou distribuir uma versão comercial.

## Desenvolvimento e testes

Na pasta do projeto:

```powershell
node --test "arena-*.test.mjs"
python -m unittest test_launch_windows test_tiktok_bridge
```

A integração com TikTok LIVE deve ser testada em uma LIVE real; os testes automatizados verificam o mapeamento de eventos, as rotas locais e o funcionamento básico do inicializador.

## Créditos e licença

Este repositório é um fork do projeto [Avatar Arena](https://github.com/abdusalam1/avatar-arena), de `abdusalam1`. O motor e a estrutura do jogo foram preservados e adaptados aqui para TikTok LIVE e português do Brasil.

O código herdado do Avatar Arena é distribuído sob a licença MIT, conforme o arquivo `LICENSE`. A dependência TikTokLive 7.0.1 declara licença **Modified AGPL-3.0** (com seções adicionais). Ela é instalada separadamente do PyPI, não foi copiada nem incorporada ao código deste repositório e mantém suas próprias obrigações. Antes de redistribuir ou oferecer uma versão como serviço, leia a licença completa da dependência.
