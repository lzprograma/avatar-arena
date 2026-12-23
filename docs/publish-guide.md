# Publicar uma versão do Avatar Arena

Este documento reúne os passos para publicar uma versão do fork `lzprograma/avatar-arena`.

## Antes de publicar

- Confira se o README explica os requisitos, a instalação e a conexão com TikTok LIVE.
- Execute os testes JavaScript e Python localmente.
- Teste o jogo em modo de demonstração.
- Teste a ponte em uma LIVE pública própria, verificando curtidas, comentários, presentes e avatares disponíveis.
- Confira se nenhum arquivo de log, perfil local, cookie, chave de assinatura ou outro dado privado foi incluído no commit.
- Leia as licenças do código-base MIT e das dependências, em especial a licença Modified AGPL-3.0 declarada pelo TikTokLive.

## Criar uma versão no GitHub

1. Abra a página do repositório.
2. Confira se `main` está atualizado.
3. Vá até **Releases → Draft a new release**.
4. Crie uma tag de versão, por exemplo `v0.2.0`.
5. Descreva as alterações e as limitações conhecidas da integração.
6. Publique a release depois dos testes.

## Checklist da integração

- [ ] Python 3.10+ instalado.
- [ ] Dependências instaladas por `pip install -r requirements.txt`.
- [ ] Interface principal em português do Brasil.
- [ ] Painel de conexão aceita `@usuário`.
- [ ] Demonstração local desligada por padrão.
- [ ] Conexão real testada em LIVE pública.
- [ ] Curtidas sem autor identificável não são atribuídas a um usuário inventado.
- [ ] Diagnóstico e log local verificados.
- [ ] OBS testado em horizontal e vertical 9:16.
- [ ] Licenças e regras atuais da plataforma revisadas.

## Observação

TikTokLive é uma biblioteca comunitária e não oficial. Uma release deve explicar que a conexão pode ser interrompida por mudanças no protocolo ou no serviço de assinatura. Não prometa compatibilidade permanente.
