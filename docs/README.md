# Documentação do Avatar Arena

O código principal fica na raiz do repositório. Esta pasta reúne guias, capturas de tela e materiais de desenvolvimento.

| Caminho | Conteúdo |
|---|---|
| `../README.md` | Instalação, conexão com TikTok LIVE e uso do jogo |
| `guia-tiktok-live.md` | Detalhes da ponte, eventos recebidos e diagnóstico |
| `screenshots/` | Demonstração, tela horizontal, tela vertical e resultados de rodadas |
| `research/` | Notas técnicas e material de pesquisa herdado do projeto-base |
| `archive/` | Protótipos antigos mantidos como referência |
| `tools/` | Ferramentas para capturar quadros, imagens e demonstrações |

## Comandos de desenvolvimento

Execute na pasta raiz do repositório:

```powershell
# Testes do motor, interface e rodadas
node --test "arena-*.test.mjs"

# Testes da ponte TikTok e do inicializador
python -m unittest test_launch_windows test_tiktok_bridge

# Abrir no navegador em modo de demonstração
python launch.py --server-only --port 8090
# http://127.0.0.1:8090/index.html?demo=1
```

A conexão com o TikTok LIVE exige dependências instaladas e uma LIVE pública ativa.
