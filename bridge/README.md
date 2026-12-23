# Ponte do TikTok LIVE

Esta pasta contém a ponte local que conecta eventos do TikTok LIVE ao Avatar Arena.

## Como funciona

- A biblioteca **TikTokLive 7.0.1** recebe curtidas, comentários, presentes, entradas e novos seguidores.
- `tiktok_bridge.py` converte os eventos para o formato usado pelo jogo.
- Os eventos são enviados por WebSocket em `ws://127.0.0.1:8765`.
- A ponte escuta somente em `127.0.0.1`; ela não expõe uma porta pública na rede.

## Instalação

Na pasta principal do projeto, execute:

```powershell
python -m pip install -r requirements.txt
```

A ponte requer Python 3.10 ou superior. O Node.js não é necessário para a integração com o TikTok.

## Execução manual

```powershell
python bridge/tiktok_bridge.py @seucanal
```

Substitua `@seucanal` pelo nome de usuário do perfil que está transmitindo. O usuário também pode ser informado pela interface do Avatar Arena.

## Eventos reconhecidos

| Evento do TikTok LIVE | Efeito no jogo |
|---|---|
| Curtida identificada | O avatar da pessoa entra na arena ou cresce |
| Curtida sem autor identificado | Soma pontos para o personagem coletivo **Torcida da live** |
| Comentário | O avatar entra ou cresce |
| Presente | O avatar recebe crescimento adicional |
| Entrada na LIVE | O avatar entra na arena |
| Novo seguidor | O avatar entra na arena |

O TikTok pode enviar curtidas agregadas sem identificar uma pessoa específica. Nesses casos, a ponte não inventa um autor: usa o personagem coletivo da torcida.

## Conexão e privacidade

A ponte recebe eventos de uma LIVE pública pelo cliente comunitário TikTokLive. Ela não solicita senha, cookie ou token da sua conta. Não compartilhe credenciais da conta para usar este projeto. Se você recebeu uma chave de API para o serviço de assinatura compatível, pode defini-la na variável de ambiente `TIKTOK_SIGN_API_KEY` antes de abrir o Avatar Arena; não coloque a chave no código nem em commits.

**Atenção:** TikTokLive é uma biblioteca não oficial baseada em engenharia reversa do protocolo Webcast. Não é uma API oficial do TikTok e pode parar de funcionar após mudanças da plataforma. Por padrão, ela usa o serviço hospedado de assinatura **Euler Stream** (`api.eulerstream.com`); para salas públicas, uma chave própria não é necessária para começar, mas há limites de uso. Uma chave de API pode aumentar esses limites. A ponte aceita `TIKTOK_SIGN_API_KEY` ou `SIGN_API_KEY`; configure a variável no ambiente antes de abrir o jogo, nunca dentro do código ou de um commit. O uso do serviço externo está sujeito às condições e à disponibilidade do provedor.

A dependência TikTokLive é distribuída separadamente pelo PyPI e possui licença própria (AGPL modificada). Ela não foi copiada para este repositório; a instalação segue os termos publicados pelo mantenedor.

## Diagnóstico

O painel de conexão do jogo mostra o estado da ponte. O botão **Diagnóstico** apresenta o processo, o usuário conectado e as últimas linhas do log em `bridge/tiktok-bridge.log`.
