# Uplift

**Gerenciador open-source de upscaling e geração de quadros para jogos da Steam no Linux: escolhido por jogo, aplicado e desfeito com um clique.**

[![Licença: MIT](https://img.shields.io/github/license/ludoviciphilip/uplift)](LICENSE)
[![Plataforma: Linux](https://img.shields.io/badge/plataforma-linux-informational)](#instala%C3%A7%C3%A3o)

[English](README.md) · [Recursos](#recursos) · [Instalação](#instalação) · [Uso](#uso) · [Alternativas](#alternativas--comparação)

![Janela do Uplift](docs/screenshot-gui.png)

O Uplift lê sua biblioteca da Steam, examina cada jogo instalado (motor, API gráfica, upscalers que o jogo já traz, anticheat) e configura o melhor caminho de upscaling que aquele jogo suporta:

## Recursos

| O jogo tem… | O Uplift faz | Qualidade |
|---|---|---|
| DLSS, XeSS ou FSR 2/3 | Instala o **[OptiScaler](https://github.com/optiscaler/OptiScaler)** e troca por **FSR 3.1** (funciona em qualquer placa) | Upscaling temporal de verdade |
| O **plugin FSR 3/2 da AMD para Unreal** embarcado, mas desligado | Liga o plugin pelo `Engine.ini` (`r.FidelityFX.FSR3.*`) na proporção que você escolher | Upscaling temporal de verdade |
| Unreal Engine 4/5 sem upscaler nenhum | Liga o **TAAU (UE4) / TSR (UE5)** do próprio motor, com o filtro de rejeição ajustado para proporções agressivas | Temporal, perto do FSR 2 |
| Nada | **gamescope + SGSR 1 / FSR 1 / NIS**, ou a camada Vulkan do **MAKO Scaler**, na resolução que você escolher | Espacial |
| Nada, mas o menu dele tem escala de renderização | Avisa: a escala do próprio jogo com o TAA dele ganha de qualquer coisa que a gente aplique por fora | Temporal (do motor) |
| Qualquer um acima | Opcionais: nitidez **CAS do vkBasalt**, geração de quadros (**lsfg-vk** ou **MAKO FG**), GameMode, MangoHud | |

### Por que não dá "FSR 2/3 em todo jogo"?

FSR 1, NIS e SGSR 1 são *espaciais*: entra um quadro pronto, sai um maior — por isso funcionam em
qualquer coisa. FSR 2/3 são *temporais*, e a documentação da própria AMD exige vetores de movimento
por pixel, o depth buffer e jitter sub-pixel injetado na câmera: tudo isso existe só dentro do
renderizador do jogo. É por isso que o
[gamescope não consegue](https://github.com/ValveSoftware/gamescope/issues/615) e que o OptiScaler
precisa de um jogo que já traga um upscaler temporal para interceptar. O que o Uplift faz é garantir
*o melhor caminho que aquele jogo realmente suporta* — e geração de quadros, que só precisa de dois
quadros prontos, essa sim funciona em qualquer jogo.

### Otimizar

O **Otimizar** escolhe a configuração por você, a partir de três coisas — em ordem crescente de
quanto merecem confiança:

1. **O que a GPU sabe fazer**, lido do Vulkan em vez de adivinhado pelo nome comercial: aritmética
   FP16, produto escalar int8 empacotado (para o XeSS só ser sugerido onde não é cilada), VRAM,
   dedicada ou integrada.
2. **Um ponto de partida grosso.** Hardware não informa fps, então essa parte é assumidamente um
   chute: um orçamento de pixels de renderização por classe de capacidade, ajustado ao objetivo.
3. **O que você mediu de verdade.** Com o `Medir` ligado, o MangoHud registra os tempos de quadro da
   sua sessão por jogo *e por configuração*; o Otimizar seguinte lê isso e troca o chute pelos seus
   próprios números ("45 fps médios, 31 de 1% low → cerca de 60 fps em Equilibrado").

Os objetivos são intenções, não presets: *qualidade de imagem*, *equilibrado*, *desempenho / menor
latência* e *60 fps na melhor qualidade*, que pode gastar geração de quadros em resolução — a GPU só
precisa renderizar metade dos quadros, então os mesmos 60 fps compram um degrau mais bonito. Jogos
com anticheat nunca recebem sugestão de geração de quadros: é justamente onde a latência tende a
importar. O Otimizar apenas preenche os campos; você revisa e clica em Aplicar. Cada escolha vem com
o motivo, inclusive "ainda não tenho medição, isto é uma estimativa".

```bash
uplift optimize "elden ring" --target fps60      # mostra a escolha e o porquê
uplift optimize "elden ring" --target fps60 --apply
```

Ressalva importante: o MangoHud não grava log com o overlay desligado, então medir implica ver o
overlay. Desligue o `Medir` para jogar sem ele — aí o Otimizar fica só no modo estimativa.

Ele também grava as **opções de inicialização** da Steam. Como a Steam reescreve esse arquivo enquanto está aberta, o Uplift fecha a Steam, grava e abre de novo. As suas opções são mantidas (variáveis, wrappers, argumentos do jogo), e erros comuns são corrigidos (`%%command`, `gamemode` no lugar de `gamemoderun`).

Tudo é registrado e **reversível**: arquivos adicionados são removidos, arquivos substituídos têm backup, as chaves do `Engine.ini` voltam ao valor anterior e as opções de inicialização voltam a ser exatamente o que eram.

## Instalação

```bash
git clone https://github.com/ludoviciphilip/uplift
cd uplift && ./install.sh
```

Precisa de Python 3.10+.

O `./install.sh` oferece instalar as ferramentas que o Uplift usa (gamescope, MangoHud, GameMode, vkBasalt, lsfg-vk, GTK/Textual) com o gerenciador de pacotes da sua distro: Arch (+AUR via paru/yay), Debian/Ubuntu, Fedora, openSUSE. `--deps` instala sem perguntar, `--no-deps` pula. O **Lossless Scaling** (exigido pelo lsfg-vk) é pago na Steam: instale e escolha o beta `lsfg-vk`.

## Uso

- `uplift`: janela. Escolha o jogo, ajuste, **Aplicar** / **Desfazer**
- `uplift --tui`: o mesmo no terminal (`a` aplica, `u` desfaz, `/` busca)
- Linha de comando, para scripts:

```bash
uplift list                                   # biblioteca + recomendação por jogo
uplift show "escape the backrooms"            # detecção + plano
uplift plan 374320 --method gamescope-sgsr --quality quality --lsfg x2-perf  # simulação
uplift plan 374320 --quality performance-plus     # 42% por eixo (x2,4), entre Desempenho e Ultra
uplift plan 374320 --scale 45                      # qualquer escala, 33-100% por eixo
uplift apply 374320 --lsfg x2-perf --fg-backend mako -y   # aplica (reinicia a Steam se estiver aberta)
uplift undo 374320 -y
uplift doctor                                 # ferramentas, monitores, placa de vídeo
```

## Observações

- **O caminho do OptiScaler é experimental**: testado de ponta a ponta numa biblioteca sintética (instalar → reaplicar → desfazer idêntico byte a byte), ainda não em muitos jogos reais com DLSS/FSR2. Relatos são bem-vindos!
- **Anticheat** (EasyAntiCheat, BattlEye…): o Uplift nunca coloca DLLs nesses jogos.
- **OptiScaler em NVIDIA GTX** com jogos que só têm DLSS é experimental (spoof de GPU + fakenvapi). Jogos com FSR 2/XeSS funcionam sem isso.
- **Unreal**: abra o jogo uma vez para ele criar a pasta de configuração. O OptiScaler *não* é recomendado em jogos Unreal que não tragam XeSS — upstream só dá suporte a esse caminho de entrada lá, então o Uplift avisa e aponta para os métodos Unreal.
- **SGSR 1 no gamescope** exige uma build recente; o Uplift lê o `gamescope --help` e bloqueia a opção quando a sua build não tem o filtro `sgsr`.
- **[MAKO Renderer](https://github.com/eugeniosegala/MAKO)** (opcional, instale pelas releases dele) é uma alternativa aos dois: o escalador e o gerador de quadros são uma camada Vulkan, então não entra compositor na jogada e o `Lossless.dll` não é necessário. O Uplift configura por jogo com `MAKO_ENV=1` + `mako-launch`, sem editar TOML. É feito pensando em AMD/RADV; NVIDIA é testado pela comunidade.
- **Geração de quadros**: `--fg-backend auto` usa o lsfg-vk quando o Lossless Scaling está instalado e o MAKO FG caso contrário. O Uplift trava o jogo em taxa do monitor ÷ multiplicador (`DXVK_FRAME_RATE`/`VKD3D_FRAME_RATE`, ou `MAKO_BASE_FPS_CAP`), para os quadros gerados caírem no ritmo da tela.
- O Uplift não redistribui o OptiScaler: baixa a versão oficial do GitHub.

## Alternativas / comparação

- **vs. instalar o [OptiScaler](https://github.com/optiscaler/OptiScaler) manualmente**: o Uplift detecta, por jogo, se dá para trocar DLSS/FSR2/XeSS por FSR 3.1 e faz a cópia de arquivos + configuração para você, com desfazer de um clique (o OptiScaler faz o upscaling; o Uplift automatiza a configuração).
- **vs. a geração de quadros do próprio [Lossless Scaling](https://store.steampowered.com/app/993090/Lossless_Scaling/)**: o Uplift usa o [lsfg-vk](https://github.com/PancakeTAS/lsfg-vk), uma camada Vulkan open-source que leva a geração de quadros do Lossless Scaling para jogos nativos/Proton no Linux, limitando a taxa do jogo para os quadros gerados caírem no ritmo da tela. O Lossless Scaling continua sendo necessário (fornece a DLL de geração de quadros que o lsfg-vk carrega).
- **vs. usar o [MAKO Renderer](https://github.com/eugeniosegala/MAKO) sozinho**: o MAKO é uma camada Vulkan de escala e geração de quadros (e não precisa do Lossless Scaling para os modelos próprios dele). O Uplift instala quando você pede (`./install.sh --mako`) e configura por jogo a partir da sua biblioteca, via `MAKO_ENV=1` e `mako-launch`, em vez de você criar perfis e casar processos na mão.
- **vs. editar `Engine.ini` ou as opções de inicialização da Steam na mão**: o Uplift encontra as chaves/flags certas para TSR/TAAU do Unreal, para o plugin FSR da AMD (`r.FidelityFX.FSR3.*` em duas seções, com o mapa de quality modes) e para o gamescope, grava com segurança (o arquivo de opções de inicialização da Steam é reescrito enquanto ela roda, então o Uplift fecha/grava/reabre por você) e reverte tudo com `uplift undo`.

### Aviso de marcas registradas

NVIDIA DLSS, AMD FSR e Intel XeSS são marcas registradas de seus respectivos donos. Lossless Scaling é marca registrada de sua desenvolvedora/publicadora, THS. Unreal Engine é marca registrada da Epic Games. O Uplift é um projeto independente e open-source, sem afiliação, patrocínio ou endosso da NVIDIA, AMD, Intel, THS, Epic Games ou Valve.

## Licença

MIT
