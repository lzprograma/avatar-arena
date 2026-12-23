# Histórico de alterações

## Versão de desenvolvimento — adaptação TikTok LIVE

### Integração com TikTok

- Removida a antiga ponte específica para Douyin.
- Criada `bridge/tiktok_bridge.py`, usando a biblioteca comunitária TikTokLive.
- Adicionados eventos de curtidas, comentários, presentes, entrada na LIVE e novos seguidores.
- Adicionado envio de eventos por WebSocket local em `127.0.0.1:8765`.
- Curtidas sem autor identificado são direcionadas ao personagem coletivo **Torcida da live**.
- Adicionados diagnóstico, log local, conexão, reconexão e encerramento da ponte pelo inicializador.

### Interface em português do Brasil

- Removida a tela de QR code e o campo de número de sala Douyin.
- Adicionado campo de perfil TikTok (`@usuário`) e controles de conectar, desconectar e diagnosticar.
- Textos da interface, avisos do jogo, títulos das rodadas e narração definidos em pt-BR.
- Mantido o motor de jogo, o Canvas 2D, a composição horizontal e o modo vertical 9:16.

### Instalação e testes

- Dependências Python: `TikTokLive==7.0.1` e `websockets`.
- Inicializador atualizado para iniciar e encerrar a ponte Python.
- Testes atualizados para validar a ponte TikTok, o inicializador e a localização pt-BR.

> A integração TikTokLive é comunitária e não oficial. A conexão depende do protocolo de LIVE e de um serviço externo de assinatura; não há garantia de funcionamento permanente.

## Versão herdada do projeto original

A implementação-base do Avatar Arena, incluindo motor, movimento, colisões, rodadas, renderização e estrutura de testes, foi preservada como ponto de partida para esta adaptação.
