# Guia da ponte TikTok LIVE

## Resumo

O Avatar Arena conecta-se ao perfil que está transmitindo, recebe eventos do TikTok LIVE e os encaminha para o motor do jogo. A ponte Python escuta somente na interface local `127.0.0.1`, na porta `8765`.

## Instalar

Na raiz do projeto:

```powershell
python -m pip install -r requirements.txt
```

O projeto exige Python 3.10 ou superior.

## Conectar

1. Coloque o perfil em LIVE.
2. Abra `start.bat` ou `start-portrait.bat`.
3. Informe `@usuario` no painel.
4. Clique em **Conectar à LIVE**.
5. Aguarde o painel indicar que a conexão foi estabelecida.

A ponte usa `TikTokLiveClient(unique_id="@usuario")`. Não é necessário inserir senha, cookie ou QR code para uma LIVE pública.

## Eventos e comportamento do jogo

| Evento | Dados usados | Efeito |
|---|---|---|
| Curtida | usuário opcional, contagem agregada | Entra/cresce o avatar; sem usuário, usa **Torcida da live** |
| Comentário | usuário, texto e avatar quando disponíveis | Entra/cresce o avatar |
| Presente | usuário, presente e quantidade | Aplica impulso de crescimento |
| Entrada | usuário e avatar quando disponíveis | Entra na arena |
| Seguidor | usuário e avatar quando disponíveis | Entra na arena |

A disponibilidade de nome e foto depende do conteúdo do evento. O avatar pode não estar presente em todos os tipos de evento. O jogo mantém o nome e usa a inicial como alternativa visual quando não há foto.

## Arquitetura das mensagens

A ponte envia JSON simples para o WebSocket local. Exemplo de curtida identificada:

```json
{
  "type": "like",
  "name": "Pessoa",
  "avatar": "https://exemplo/avatar.webp",
  "count": 8
}
```

Exemplo de curtida sem identificação:

```json
{
  "type": "like",
  "name": "Torcida da live",
  "avatar": "",
  "count": 8
}
```

Os tipos reconhecidos pelo motor são `like`, `comment`, `gift`, `join` e `follow`.

## Diagnóstico

- Use o botão **Diagnóstico** na interface.
- Consulte `bridge/tiktok-bridge.log` para ver tentativas de conexão e erros.
- Se a porta 8765 estiver ocupada, encerre outra instância da aplicação.
- Para reiniciar, clique em **Desconectar** e depois em **Conectar à LIVE**.

## Limitações técnicas

TikTokLive é um cliente comunitário e não oficial, construído com engenharia reversa do protocolo Webcast. Não é uma API oficial do TikTok. A conexão usa um serviço externo de assinatura e pode sofrer interrupções se o TikTok alterar seu protocolo ou seus controles.

Curtidas podem chegar agregadas e sem identificação individual. Nesses casos, o jogo não atribui a curtida a uma pessoa específica.

A ponte foi pensada para conectar uma LIVE pública do perfil do próprio usuário. O uso deve respeitar os termos e as regras atuais da plataforma.
